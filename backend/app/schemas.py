from pydantic import BaseModel, Field


class SongOut(BaseModel):
    id: int
    title: str
    artist: str
    album: str | None = None
    year: int | None = None

    class Config:
        from_attributes = True


class SegmentOut(BaseModel):
    id: int
    order_index: int
    label: str
    lyrics: str

    class Config:
        from_attributes = True


class SongDetailOut(SongOut):
    segments: list[SegmentOut] = []


class PitchStats(BaseModel):
    mean_hz: float | None = None
    median_hz: float | None = None
    voiced_ratio: float = Field(ge=0, le=1)


class EvaluationResult(BaseModel):
    segment_id: int
    pitch_match_score: float = Field(ge=0, le=100, description="0-100 alignment score")
    timing_notes: str
    pitch_feedback: list[str]
    tone_and_cadence_feedback: list[str]
    practice_methods: list[str]
    summary: str
    stats: PitchStats
