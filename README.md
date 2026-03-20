# Vocal Assistant AI

Demo app for **practicing vocals against a reference**: pick a song section from a small SQLite-backed catalog, record your take in the browser, and the API estimates pitch (fundamental frequency) with **librosa**, compares it to a **stored reference contour** for that lyric segment, and returns **corrective prompts** plus common **practice methods**.

> **Note:** Reference pitch curves for “If I Knew” are **approximate / illustrative** for development. Replace them with your own measured contours or licensed stems for production use.

## Architecture

- **Backend:** FastAPI + SQLAlchemy (SQLite) + librosa (`pyin` for \(f_0\))
- **Frontend:** Vite + React (microphone → WebM upload)
- **“Database”:** Songs and segments live in `vocal_assistant.db` (created on first run); reference pitch is JSON per segment (`piecewise_hz` time–Hz points).

## Setup

### 1. Backend

```bash
cd vocal-assistant-ai/backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**WebM decoding:** Browser recordings are usually **WebM/Opus**. `librosa` loads them via `audioread`, which typically needs **FFmpeg** on your PATH (e.g. `brew install ffmpeg` on macOS).

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend

```bash
cd vocal-assistant-ai/frontend
npm install
npm run dev
```

Open the URL shown (default `http://localhost:5173`). The dev server **proxies** `/api` to `http://127.0.0.1:8000`.

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Liveness |
| GET | `/api/songs` | List songs |
| GET | `/api/songs/{id}` | Song + segments (lyrics, no raw reference in response) |
| POST | `/api/evaluate` | Form: `song_id`, `segment_id`, `file` (audio) → evaluation JSON |

## Extending reference data

Each `SongSegment.reference_pitch_json` can use:

- **`piecewise_hz`:** `{ "type": "piecewise_hz", "points": [ {"t": 0, "hz": 220}, ... ] }`
- **`constant_midi`:** `{ "type": "constant_midi", "midi": 60 }`

Add rows via SQLAlchemy or a small script; restart is enough if you bypass the seed (seed only runs when the DB is empty).

## Limitations (honest MVP)

- **Pitch vs. “tone”:** The pipeline scores **pitch alignment** to a reference curve; timbre/tone is only addressed in **text suggestions**, not DSP-matched “Bruno tone” modeling.
- **Timing:** Not scored from audio in this demo; copy mentions rhythm practice.
- **Legal:** Do not ship commercial Bruno Mars stems without rights; use your own references.

## License

MIT (project scaffold). Song references and artist names are for demonstration only.
