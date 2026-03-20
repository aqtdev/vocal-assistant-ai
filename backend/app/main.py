import tempfile
from pathlib import Path

import numpy as np
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Song, SongSegment
from app.schemas import EvaluationResult, SongDetailOut, SongOut
from app.seed import seed_if_empty
from app.services.evaluation import build_feedback
from app.services.pitch_analysis import compare_to_reference, extract_f0

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Vocal Assistant AI",
    description="Demo API: compare sung audio to reference pitch contours and get corrective guidance.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    db = next(get_db())
    try:
        seed_if_empty(db)
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/songs", response_model=list[SongOut])
def list_songs(db: Session = Depends(get_db)):
    return db.query(Song).order_by(Song.id).all()


@app.get("/api/songs/{song_id}", response_model=SongDetailOut)
def get_song(song_id: int, db: Session = Depends(get_db)):
    song = db.query(Song).filter(Song.id == song_id).first()
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")
    segs = sorted(song.segments, key=lambda s: s.order_index)
    return SongDetailOut(
        id=song.id,
        title=song.title,
        artist=song.artist,
        album=song.album,
        year=song.year,
        segments=[
            {
                "id": s.id,
                "order_index": s.order_index,
                "label": s.label,
                "lyrics": s.lyrics,
            }
            for s in segs
        ],
    )


@app.post("/api/evaluate", response_model=EvaluationResult)
async def evaluate(
    song_id: int = Form(...),
    segment_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    seg = (
        db.query(SongSegment)
        .filter(SongSegment.id == segment_id, SongSegment.song_id == song_id)
        .first()
    )
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found for this song")

    suffix = Path(file.filename or "clip.webm").suffix or ".webm"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        times, f0, _sr = extract_f0(tmp_path)
        comparison = compare_to_reference(times, f0, seg.reference_pitch_json)
        result = build_feedback(seg.id, seg.label, seg.lyrics, comparison)
        valid = np.isfinite(f0) & (f0 > 0)
        if np.any(valid):
            result.stats.mean_hz = float(np.mean(f0[valid]))
            result.stats.median_hz = float(np.median(f0[valid]))
        return result
    finally:
        Path(tmp_path).unlink(missing_ok=True)
