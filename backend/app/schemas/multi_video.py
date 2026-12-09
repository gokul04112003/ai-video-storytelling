"""Pydantic schemas for Multi-Video (N-video) Story Generation & Multilingual Narration."""

from datetime import datetime
from pydantic import BaseModel, Field


class MultiVideoSessionCreate(BaseModel):
    """Payload to start a multi-video storytelling session."""

    title: str = Field(default="Multi-Video Story", min_length=2, max_length=160)


class MultiVideoReorderRequest(BaseModel):
    """Updated clip ordering submitted by user drag-and-drop or AI suggestion acceptance."""

    clip_ids: list[str] = Field(..., min_length=1)


class MultiVideoGenerateRequest(BaseModel):
    """Parameters for combined story generation and multilingual AI voice narration."""

    language: str = Field(..., pattern="^(english|tamil|tanglish)$")
    voice_gender: str = Field(default="female", pattern="^(female|male)$")
    use_ai_suggested_order: bool = False
    synthesize_audio: bool = True


class VoicePreviewRequest(BaseModel):
    """Payload to generate a short voice preview sample."""

    language: str = Field(..., pattern="^(english|tamil|tanglish)$")
    voice_gender: str = Field(default="female", pattern="^(female|male)$")


class MultiVideoSceneEvent(BaseModel):
    """Single detected scene/event inside an uploaded video."""

    scene_index: int
    start_time: float
    end_time: float
    duration_sec: float
    keyframe_url: str
    visual_caption: str
    objects: list[str]
    activity: str
    environment: str
    faces_count: int
    emotion: str
    transcript: str


class IndividualVideoAnalysis(BaseModel):
    """Complete independent AI understanding of one uploaded video."""

    clip_id: str
    order_index: int
    filename: str
    duration_sec: float
    width: int
    height: int
    fps: float
    video_url: str
    thumbnail_url: str
    main_context: str
    description: str
    environment: str
    objects: list[str]
    people_present: bool
    activities: list[str]
    emotions: list[str]
    speech_summary: str
    events: list[MultiVideoSceneEvent]


class MultiVideoClipResponse(BaseModel):
    """Uploaded video clip card metadata and optional analysis."""

    id: str
    session_id: str
    order_index: int
    filename: str
    file_size: int
    duration_sec: float
    fps: float
    width: int
    height: int
    upload_status: str
    video_url: str
    thumbnail_url: str
    analysis: IndividualVideoAnalysis | None = None
    created_at: datetime


class VideoBridgeLink(BaseModel):
    """Connection between two adjacent videos in the storyline."""

    from_clip_id: str
    to_clip_id: str
    from_label: str
    to_label: str
    is_related: bool
    is_creative_bridge: bool
    relationship_type: str
    similarity_score: float
    shared_elements: list[str]
    bridge_explanation: str
    recommended_transition: str


class StoryConnectionResult(BaseModel):
    """Multi-video narrative connection map and optional sequence suggestion."""

    overall_similarity_score: float
    overall_relationship: str
    summary_explanation: str
    bridges: list[VideoBridgeLink]
    user_order_ids: list[str]
    suggested_order_ids: list[str]
    has_better_sequence_suggestion: bool
    sequence_suggestion_reason: str


class CombinedStoryScene(BaseModel):
    """Synchronized scene entry inside the combined multi-video story."""

    scene_num: int
    clip_id: str
    source_video_index: int
    source_filename: str
    start_time: float
    end_time: float
    duration_sec: float
    keyframe_url: str
    video_url: str
    transition_in: str
    visual_summary: str
    narration_text: str


class CombinedStoryOutput(BaseModel):
    """Complete combined story structure + scene-by-scene narration."""

    title: str
    language: str
    voice_gender: str
    introduction: str
    connection_bridge: str
    middle_section: str
    conclusion: str
    full_story_text: str
    scenes: list[CombinedStoryScene]


class MultiVideoSessionResponse(BaseModel):
    """Full API payload for an N-video storytelling session."""

    id: str
    owner_id: str
    title: str
    status: str
    progress: int
    current_stage: str
    error_message: str
    clips: list[MultiVideoClipResponse]
    connection: StoryConnectionResult | None = None
    combined_story: CombinedStoryOutput | None = None
    language: str
    voice_gender: str
    narration_audio_url: str
    created_at: datetime
    updated_at: datetime
