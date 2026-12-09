"""Database entities for users, projects, media, shots, timelines, and jobs."""

from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid4())


class User(Base):
    """Authenticated platform user (creator or admin)."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="creator")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    projects: Mapped[list["Project"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Project(Base):
    """Video storytelling workspace belonging to a user."""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    template: Mapped[str] = mapped_column(String(64), default="intro_buildup_climax_resolution")
    status: Mapped[str] = mapped_column(String(32), default="created")
    processing_time_sec: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    owner: Mapped["User"] = relationship(back_populates="projects")
    assets: Mapped[list["MediaAsset"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    shots: Mapped[list["Shot"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    timeline_versions: Mapped[list["TimelineVersion"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    jobs: Mapped[list["AnalysisJob"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class MediaAsset(Base):
    """Uploaded raw video or audio clip."""

    __tablename__ = "media_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(Text)
    media_type: Mapped[str] = mapped_column(String(20), default="video")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    fps: Mapped[float] = mapped_column(Float, default=24.0)
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["Project"] = relationship(back_populates="assets")
    shots: Mapped[list["Shot"]] = relationship(back_populates="asset", cascade="all, delete-orphan")


class Shot(Base):
    """Detected shot segment with visual, audio, semantic, narration, and quality attributes."""

    __tablename__ = "shots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_assets.id"), index=True)
    shot_index: Mapped[int] = mapped_column(Integer)
    start_time: Mapped[float] = mapped_column(Float)
    end_time: Mapped[float] = mapped_column(Float)
    duration_sec: Mapped[float] = mapped_column(Float)
    keyframe_path: Mapped[str] = mapped_column(Text, default="")
    shot_type: Mapped[str] = mapped_column(String(32), default="medium")
    camera_movement: Mapped[str] = mapped_column(String(32), default="static")
    subject: Mapped[str] = mapped_column(String(120), default="scene")
    caption: Mapped[str] = mapped_column(Text, default="")
    narration_line: Mapped[str] = mapped_column(Text, default="")
    tags_json: Mapped[str] = mapped_column(Text, default="[]")
    blur_score: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_score: Mapped[float] = mapped_column(Float, default=0.0)
    shakiness_score: Mapped[float] = mapped_column(Float, default=0.0)
    faces_count: Mapped[int] = mapped_column(Integer, default=0)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    audio_type: Mapped[str] = mapped_column(String(32), default="ambient")
    bpm: Mapped[float] = mapped_column(Float, default=0.0)
    emotion: Mapped[str] = mapped_column(String(32), default="neutral")
    transcript: Mapped[str] = mapped_column(Text, default="")
    story_role: Mapped[str] = mapped_column(String(40), default="Build-up")
    cluster_id: Mapped[int] = mapped_column(Integer, default=0)
    is_weak: Mapped[bool] = mapped_column(Boolean, default=False)
    weak_reason: Mapped[str] = mapped_column(String(200), default="")
    is_redundant: Mapped[bool] = mapped_column(Boolean, default=False)
    embedding_json: Mapped[str] = mapped_column(Text, default="[]")

    project: Mapped["Project"] = relationship(back_populates="shots")
    asset: Mapped["MediaAsset"] = relationship(back_populates="shots")


class TimelineVersion(Base):
    """Saved or AI-generated timeline sequence version with story narration."""

    __tablename__ = "timeline_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    label: Mapped[str] = mapped_column(String(120), default="AI Suggested Sequence")
    template: Mapped[str] = mapped_column(String(64), default="intro_buildup_climax_resolution")
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    score_breakdown_json: Mapped[str] = mapped_column(Text, default="{}")
    items_json: Mapped[str] = mapped_column(Text, default="[]")
    narration_tone: Mapped[str] = mapped_column(String(32), default="cinematic")
    narration_script: Mapped[str] = mapped_column(Text, default="")
    narration_audio_path: Mapped[str] = mapped_column(Text, default="")
    proxy_video_path: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["Project"] = relationship(back_populates="timeline_versions")


class AnalysisJob(Base):
    """Async analysis job tracking progress across pipeline stages."""

    __tablename__ = "analysis_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    current_stage: Mapped[str] = mapped_column(String(80), default="queued")
    error_message: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="jobs")


class MultiVideoStory(Base):
    """N-video analysis, intelligent story connection, and multilingual narration session."""

    __tablename__ = "multi_video_stories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160), default="Multi-Video Story")
    status: Mapped[str] = mapped_column(String(32), default="draft")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    current_stage: Mapped[str] = mapped_column(String(120), default="Ready to upload")
    error_message: Mapped[str] = mapped_column(Text, default="")
    video1_meta_json: Mapped[str] = mapped_column(Text, default="{}")
    video2_meta_json: Mapped[str] = mapped_column(Text, default="{}")
    video1_analysis_json: Mapped[str] = mapped_column(Text, default="{}")
    video2_analysis_json: Mapped[str] = mapped_column(Text, default="{}")
    connection_json: Mapped[str] = mapped_column(Text, default="{}")
    combined_story_json: Mapped[str] = mapped_column(Text, default="{}")
    language: Mapped[str] = mapped_column(String(24), default="")
    voice_gender: Mapped[str] = mapped_column(String(16), default="female")
    narration_audio_path: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    clips: Mapped[list["MultiVideoClip"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="MultiVideoClip.order_index",
    )


class MultiVideoClip(Base):
    """Individual uploaded video clip inside a multi-video storytelling session."""

    __tablename__ = "multi_video_clips"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("multi_video_stories.id"), index=True)
    order_index: Mapped[int] = mapped_column(Integer, default=1)
    filename: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(Text)
    thumbnail_path: Mapped[str] = mapped_column(Text, default="")
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    fps: Mapped[float] = mapped_column(Float, default=24.0)
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    upload_status: Mapped[str] = mapped_column(String(32), default="uploaded")
    analysis_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    session: Mapped["MultiVideoStory"] = relationship(back_populates="clips")
