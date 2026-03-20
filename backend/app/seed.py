import json

from sqlalchemy.orm import Session

from app.models import Song, SongSegment


def seed_if_empty(db: Session) -> None:
    if db.query(Song).first():
        return

    song = Song(
        title="If I Knew",
        artist="Bruno Mars",
        album="Unorthodox Jukebox",
        year=2012,
    )
    db.add(song)
    db.flush()

    segments = [
        {
            "order_index": 0,
            "label": "Opening hook",
            "lyrics": "Oh, oh, oh I, oh I, oh I, oh I",
            "reference": {
                "type": "piecewise_hz",
                "points": [
                    {"t": 0.0, "hz": 220},
                    {"t": 0.35, "hz": 233},
                    {"t": 0.7, "hz": 220},
                    {"t": 1.05, "hz": 233},
                    {"t": 1.4, "hz": 220},
                    {"t": 1.75, "hz": 233},
                    {"t": 2.1, "hz": 220},
                ],
            },
        },
        {
            "order_index": 1,
            "label": "Title line",
            "lyrics": "If I knew then what I know now",
            "reference": {
                "type": "piecewise_hz",
                "points": [
                    {"t": 0.0, "hz": 196},
                    {"t": 0.4, "hz": 220},
                    {"t": 0.85, "hz": 233},
                    {"t": 1.2, "hz": 220},
                    {"t": 1.65, "hz": 196},
                    {"t": 2.1, "hz": 174},
                ],
            },
        },
        {
            "order_index": 2,
            "label": "Follow-up",
            "lyrics": "I wouldn't have said what I said",
            "reference": {
                "type": "piecewise_hz",
                "points": [
                    {"t": 0.0, "hz": 174},
                    {"t": 0.45, "hz": 196},
                    {"t": 0.9, "hz": 220},
                    {"t": 1.35, "hz": 196},
                    {"t": 1.8, "hz": 174},
                ],
            },
        },
    ]

    for s in segments:
        db.add(
            SongSegment(
                song_id=song.id,
                order_index=s["order_index"],
                label=s["label"],
                lyrics=s["lyrics"],
                reference_pitch_json=json.dumps(s["reference"]),
            )
        )

    db.commit()
