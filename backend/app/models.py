from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Song(Base):
    __tablename__ = "songs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    artist: Mapped[str] = mapped_column(String(200), nullable=False)
    album: Mapped[str | None] = mapped_column(String(200), nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    segments: Mapped[list["SongSegment"]] = relationship(
        "SongSegment", back_populates="song", cascade="all, delete-orphan"
    )


class SongSegment(Base):
    __tablename__ = "song_segments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id"), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    lyrics: Mapped[str] = mapped_column(Text, nullable=False)
    reference_pitch_json: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    song: Mapped["Song"] = relationship("Song", back_populates="segments")
