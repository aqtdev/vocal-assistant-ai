import json
from pathlib import Path
from typing import Any

import librosa
import numpy as np


def hz_to_midi(hz: np.ndarray) -> np.ndarray:
    hz = np.maximum(hz, 1e-6)
    return 12.0 * np.log2(hz / 440.0) + 69.0


def midi_to_hz(midi: float) -> float:
    return float(440.0 * 2.0 ** ((midi - 69.0) / 12.0))


def extract_f0(
    audio_path: str | Path,
    sr: int | None = None,
) -> tuple[np.ndarray, np.ndarray, int]:
    y, sr = librosa.load(str(audio_path), sr=sr, mono=True)
    if y.size == 0:
        return np.array([]), np.array([]), sr

    f0, voiced_flag, _ = librosa.pyin(
        y,
        fmin=librosa.note_to_hz("C2"),
        fmax=librosa.note_to_hz("C7"),
        sr=sr,
        frame_length=2048,
        hop_length=512,
    )
    times = librosa.frames_to_time(np.arange(len(f0)), sr=sr, hop_length=512)
    return times, f0, sr


def parse_reference(reference_pitch_json: str) -> dict[str, Any]:
    return json.loads(reference_pitch_json)


def reference_curve_hz(ref: dict[str, Any], times: np.ndarray) -> np.ndarray | None:
    if times.size == 0:
        return None
    kind = ref.get("type", "piecewise_hz")
    if kind == "piecewise_hz":
        points = ref.get("points", [])
        if not points:
            return None
        t_pts = np.array([p["t"] for p in points], dtype=float)
        hz_pts = np.array([p["hz"] for p in points], dtype=float)
        return np.interp(times, t_pts, hz_pts, left=hz_pts[0], right=hz_pts[-1])
    if kind == "constant_midi":
        midi = float(ref.get("midi", 60))
        return np.full_like(times, midi_to_hz(midi), dtype=float)
    return None


def compare_to_reference(
    times: np.ndarray,
    f0_hz: np.ndarray,
    reference_pitch_json: str,
) -> dict[str, Any]:
    ref = parse_reference(reference_pitch_json)
    ref_hz = reference_curve_hz(ref, times)
    valid = np.isfinite(f0_hz) & (f0_hz > 0)
    if ref_hz is None or not np.any(valid):
        return {
            "score": 0.0,
            "mean_abs_cents": None,
            "voiced_ratio": float(np.mean(valid)) if times.size else 0.0,
            "user_midi_median": None,
            "ref_midi_median": None,
        }

    f0_midi = hz_to_midi(np.where(valid, f0_hz, np.nan))
    ref_midi = hz_to_midi(ref_hz)
    delta_cents = (f0_midi - ref_midi) * 100.0
    abs_cents = np.abs(delta_cents[valid])
    mean_abs_cents = float(np.nanmean(abs_cents)) if abs_cents.size else None

    score = 100.0
    if mean_abs_cents is not None:
        score = max(0.0, 100.0 - min(mean_abs_cents * 1.2, 100.0))

    user_midi_med = float(np.nanmedian(f0_midi[valid]))
    ref_midi_med = float(np.nanmedian(ref_midi[valid]))

    return {
        "score": float(score),
        "mean_abs_cents": mean_abs_cents,
        "voiced_ratio": float(np.mean(valid)),
        "user_midi_median": user_midi_med,
        "ref_midi_median": ref_midi_med,
    }
