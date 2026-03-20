import { useCallback, useEffect, useMemo, useState } from "react";

type Song = {
  id: number;
  title: string;
  artist: string;
  album: string | null;
  year: number | null;
};

type Segment = {
  id: number;
  order_index: number;
  label: string;
  lyrics: string;
};

type Evaluation = {
  segment_id: number;
  pitch_match_score: number;
  timing_notes: string;
  pitch_feedback: string[];
  tone_and_cadence_feedback: string[];
  practice_methods: string[];
  summary: string;
  stats: {
    mean_hz: number | null;
    median_hz: number | null;
    voiced_ratio: number;
  };
};

const api = (path: string) => path;

export default function App() {
  const [songs, setSongs] = useState<Song[]>([]);
  const [songId, setSongId] = useState<number | "">("");
  const [segments, setSegments] = useState<Segment[]>([]);
  const [segmentId, setSegmentId] = useState<number | "">("");
  const [songLoading, setSongLoading] = useState(false);
  const [evalLoading, setEvalLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [evalResult, setEvalResult] = useState<Evaluation | null>(null);

  const [recorder, setRecorder] = useState<MediaRecorder | null>(null);
  const [recording, setRecording] = useState(false);
  const [chunks, setChunks] = useState<BlobPart[]>([]);

  useEffect(() => {
    fetch(api("/api/songs"))
      .then((r) => r.json())
      .then((data: Song[]) => {
        setSongs(data);
        if (data.length && songId === "") {
          setSongId(data[0].id);
        }
      })
      .catch(() => setError("Could not load songs. Is the API running on :8000?"));
  }, []);

  useEffect(() => {
    if (songId === "") return;
    setSongLoading(true);
    setError(null);
    fetch(api(`/api/songs/${songId}`))
      .then((r) => {
        if (!r.ok) throw new Error("Song not found");
        return r.json();
      })
      .then((data: { segments: Segment[] }) => {
        const segs = [...data.segments].sort((a, b) => a.order_index - b.order_index);
        setSegments(segs);
        setSegmentId(segs[0]?.id ?? "");
        setEvalResult(null);
      })
      .catch((e) => setError(String(e.message)))
      .finally(() => setSongLoading(false));
  }, [songId]);

  const selectedSegment = useMemo(
    () => segments.find((s) => s.id === segmentId),
    [segments, segmentId]
  );

  const startRecording = useCallback(async () => {
    setError(null);
    setEvalResult(null);
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : "audio/webm";
    const rec = new MediaRecorder(stream, { mimeType: mime });
    const parts: BlobPart[] = [];
    rec.ondataavailable = (e) => {
      if (e.data.size) parts.push(e.data);
    };
    rec.onstop = () => {
      setChunks(parts);
      stream.getTracks().forEach((t) => t.stop());
    };
    rec.start();
    setRecorder(rec);
    setRecording(true);
  }, []);

  const stopRecording = useCallback(() => {
    if (!recorder) return;
    recorder.stop();
    setRecorder(null);
    setRecording(false);
  }, [recorder]);

  const submitRecording = useCallback(async () => {
    if (songId === "" || segmentId === "" || !chunks.length) {
      setError("Select a song and segment, then record audio.");
      return;
    }
    setError(null);
    setEvalLoading(true);
    const blob = new Blob(chunks, { type: "audio/webm" });
    const fd = new FormData();
    fd.append("song_id", String(songId));
    fd.append("segment_id", String(segmentId));
    fd.append("file", blob, "take.webm");
    try {
      const res = await fetch(api("/api/evaluate"), { method: "POST", body: fd });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || res.statusText);
      }
      const data: Evaluation = await res.json();
      setEvalResult(data);
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Upload failed. Ensure FFmpeg is installed for WebM decoding, or try again."
      );
    } finally {
      setEvalLoading(false);
    }
  }, [chunks, songId, segmentId]);

  return (
    <>
      <h1>Vocal Assistant AI</h1>
      <p className="sub">
        Pick a song section, sing along, and get pitch-focused feedback against a stored reference
        contour (demo data for <strong>If I Knew</strong>).
      </p>

      <div className="panel">
        <label htmlFor="song">Song</label>
        <select
          id="song"
          value={songId === "" ? "" : String(songId)}
          onChange={(e) => setSongId(Number(e.target.value))}
        >
          {songs.map((s) => (
            <option key={s.id} value={s.id}>
              {s.title} — {s.artist}
            </option>
          ))}
        </select>
      </div>

      <div className="panel">
        <label htmlFor="seg">Section to practice</label>
        <select
          id="seg"
          value={segmentId === "" ? "" : String(segmentId)}
          onChange={(e) => setSegmentId(Number(e.target.value))}
          disabled={!segments.length}
        >
          {segments.map((s) => (
            <option key={s.id} value={s.id}>
              {s.label}
            </option>
          ))}
        </select>
        {selectedSegment && <p className="lyrics">{selectedSegment.lyrics}</p>}
      </div>

      <div className="panel">
        <label>Recording</label>
        <div className="row" style={{ marginTop: "0.35rem" }}>
          <span className="pill">
            <span className={`dot ${recording ? "rec" : ""}`} />
            {recording ? "Recording…" : "Idle"}
          </span>
          <button
            type="button"
            className="btn btn-primary"
            onClick={startRecording}
            disabled={recording || songId === "" || segmentId === ""}
          >
            Start
          </button>
          <button type="button" className="btn btn-danger" onClick={stopRecording} disabled={!recording}>
            Stop
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={submitRecording}
            disabled={!chunks.length || evalLoading || songLoading}
          >
            {evalLoading ? "Analyzing…" : "Analyze take"}
          </button>
        </div>
        <p className="sub" style={{ marginTop: "0.85rem", marginBottom: 0 }}>
          Grant microphone access. After stopping, press <strong>Analyze take</strong> to compare your
          pitch to the reference model for that line.
        </p>
      </div>

      {error && (
        <div className="panel error">
          <strong>Issue:</strong> {error}
        </div>
      )}

      {evalResult && (
        <div className="panel">
          <label>Results</label>
          <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-end" }}>
            <div>
              <div className="sub" style={{ margin: 0 }}>
                Pitch alignment (vs. stored reference)
              </div>
              <div className="score">{Math.round(evalResult.pitch_match_score)}</div>
            </div>
            <div className="mono">
              voiced: {(evalResult.stats.voiced_ratio * 100).toFixed(0)}%
              <br />
              {evalResult.stats.median_hz != null && (
                <>
                  median ƒ₀ ≈ {evalResult.stats.median_hz.toFixed(1)} Hz
                </>
              )}
            </div>
          </div>
          <p style={{ marginTop: "0.75rem" }}>{evalResult.summary}</p>
          <p className="sub">{evalResult.timing_notes}</p>
          <label style={{ marginTop: "0.75rem" }}>Pitch</label>
          <ul className="feedback">
            {evalResult.pitch_feedback.map((t, i) => (
              <li key={i}>{t}</li>
            ))}
          </ul>
          <label style={{ marginTop: "0.75rem" }}>Tone & cadence</label>
          <ul className="feedback">
            {evalResult.tone_and_cadence_feedback.map((t, i) => (
              <li key={i}>{t}</li>
            ))}
          </ul>
          <label style={{ marginTop: "0.75rem" }}>Practice methods</label>
          <ul className="feedback">
            {evalResult.practice_methods.map((t, i) => (
              <li key={i}>{t}</li>
            ))}
          </ul>
        </div>
      )}

      <p className="sub" style={{ fontSize: "0.85rem" }}>
        Reference curves in the database are <strong>illustrative</strong> for development—not an
        official isolated vocal stem. Swap in your own JSON contours per segment for higher fidelity.
      </p>
    </>
  );
}
