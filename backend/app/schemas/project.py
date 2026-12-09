"""Schemas for projects, shots, timelines, story narration, jobs, and admin analytics."""

from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    """Payload to create a storytelling project."""

    title: str = Field(..., min_length=2, max_length=160)
    description: str = Field(default="", max_length=2000)
    template: str = Field(default="intro_buildup_climax_resolution")


class MediaAssetResponse(BaseModel):
    """Metadata for an uploaded raw media file."""

    id: str
    project_id: str
    filename: str
    media_type: str
    file_size: int
    duration_sec: float
    fps: float
    width: int
    height: int
    stream_url: str
    created_at: datetime


class ShotResponse(BaseModel):
    """Detailed shot analysis result."""

    id: str
    project_id: str
    asset_id: str
    shot_index: int
    start_time: float
    end_time: float
    duration_sec: float
    keyframe_url: str
    shot_type: str
    camera_movement: str
    subject: str
    caption: str
    narration_line: str
    tags: list[str]
    blur_score: float
    exposure_score: float
    shakiness_score: float
    faces_count: int
    quality_score: float
    audio_type: str
    bpm: float
    emotion: str
    transcript: str
    story_role: str
    cluster_id: int
    is_weak: bool
    weak_reason: str
    is_redundant: bool


class TimelineItem(BaseModel):
    """Single clip placement on an editable timeline."""

    shot_id: str
    order_index: int
    story_role: str
    transition_in: str = "cut"
    transition_reason: str = ""
    recommended_duration: float
    included: bool = True
    continuity_warning: str = ""
    narration_line: str = ""


class TimelineVersionResponse(BaseModel):
    """Timeline sequence with storytelling score breakdown and narration."""

    id: str
    project_id: str
    version_number: int
    label: str
    template: str
    overall_score: float
    score_breakdown: dict[str, float]
    items: list[TimelineItem]
    narration_tone: str
    narration_script: str
    narration_audio_url: str
    proxy_video_url: str
    created_at: datetime


class RescoreRequest(BaseModel):
    """User-edited timeline submitted for instant re-scoring and version saving."""

    label: str = Field(default="Custom Edit")
    template: str | None = None
    items: list[TimelineItem]
    save_version: bool = False


class SequenceGenerateRequest(BaseModel):
    """Request to generate alternative AI sequences for a template."""

    template: str = Field(default="intro_buildup_climax_resolution")


class NarrateRequest(BaseModel):
    """Request to generate or update story narration and synthesize voiceover audio."""

    version_id: str | None = None
    tone: str = Field(default="cinematic", pattern="^(cinematic|documentary|vlog|poetic)$")
    custom_lines: dict[str, str] | None = None
    synthesize_audio: bool = True


class JobStatusResponse(BaseModel):
    """Background analysis job status."""

    id: str
    project_id: str
    status: str
    progress: int
    current_stage: str
    error_message: str
    started_at: datetime
    finished_at: datetime | None = None


class ProjectResponse(BaseModel):
    """Project summary or full workspace view."""

    id: str
    owner_id: str
    title: str
    description: str
    template: str
    status: str
    processing_time_sec: float
    created_at: datetime
    updated_at: datetime
    assets_count: int = 0
    shots_count: int = 0


class ProjectDetailResponse(ProjectResponse):
    """Full project payload with assets, shots, timelines, and latest job."""

    assets: list[MediaAssetResponse]
    shots: list[ShotResponse]
    timeline_versions: list[TimelineVersionResponse]
    latest_job: JobStatusResponse | None = None


class AdminAnalyticsResponse(BaseModel):
    """System-wide metrics for the admin dashboard."""

    total_users: int
    total_projects: int
    total_assets: int
    total_shots: int
    avg_processing_time_sec: float
    storage_used_mb: float
    most_used_templates: list[dict[str, str | int]]
    recent_jobs: list[JobStatusResponse]
