"""N-Video Story Generation & Multilingual Narration API endpoints."""

import json
from pathlib import Path
import shutil
from uuid import uuid4
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.audio_processing.narrator_tts import synthesize_narration_audio, synthesize_voice_preview
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.security import get_current_user
from app.models.database import SessionLocal, get_db
from app.models.entities import MultiVideoClip, MultiVideoStory, User
from app.schemas.multi_video import (
    MultiVideoClipResponse,
    MultiVideoGenerateRequest,
    MultiVideoReorderRequest,
    MultiVideoSessionCreate,
    MultiVideoSessionResponse,
    VoicePreviewRequest,
)
from app.storytelling.multi_video_engine import (
    analyze_all_videos_connection,
    analyze_clip_video,
    extract_video_thumbnail,
    generate_combined_multivideo_story,
)
from app.video_processing.shot_detector import inspect_video_metadata

router = APIRouter(prefix="/multi-video", tags=["multi-video"])
logger = setup_logging()

_ALLOWED_VIDEO_EXT = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
_MAX_UPLOAD_BYTES = 500 * 1024 * 1024  # 500 MB


def _session_root(session_id: str) -> Path:
    return settings.upload_dir / "multi_video" / session_id


def _file_url(session_id: str, abs_path: str) -> str:
    if not abs_path:
        return ""
    root = _session_root(session_id).resolve()
    target = Path(abs_path).resolve()
    if root not in target.parents:
        return ""
    rel = target.relative_to(root)
    return f"{settings.api_prefix}/multi-video/sessions/{session_id}/files/{rel.as_posix()}"


def _get_owned_session(db: Session, session_id: str, user: User) -> MultiVideoStory:
    sess = db.query(MultiVideoStory).filter(MultiVideoStory.id == session_id).first()
    if sess is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Multi-video session not found")
    if sess.owner_id != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return sess


def _serialize_clip(clip: MultiVideoClip) -> MultiVideoClipResponse:
    analysis = json.loads(clip.analysis_json or "{}")
    return MultiVideoClipResponse(
        id=clip.id,
        session_id=clip.session_id,
        order_index=clip.order_index,
        filename=clip.filename,
        file_size=clip.file_size,
        duration_sec=clip.duration_sec,
        fps=clip.fps,
        width=clip.width,
        height=clip.height,
        upload_status=clip.upload_status,
        video_url=_file_url(clip.session_id, clip.file_path),
        thumbnail_url=_file_url(clip.session_id, clip.thumbnail_path) if clip.thumbnail_path else "",
        analysis=analysis or None,
        created_at=clip.created_at,
    )


def _serialize_session(sess: MultiVideoStory) -> MultiVideoSessionResponse:
    clips = sorted(sess.clips, key=lambda c: c.order_index)
    conn = json.loads(sess.connection_json or "{}")
    comb = json.loads(sess.combined_story_json or "{}")

    return MultiVideoSessionResponse(
        id=sess.id,
        owner_id=sess.owner_id,
        title=sess.title,
        status=sess.status,
        progress=sess.progress,
        current_stage=sess.current_stage,
        error_message=sess.error_message,
        clips=[_serialize_clip(c) for c in clips],
        connection=conn or None,
        combined_story=comb or None,
        language=sess.language,
        voice_gender=sess.voice_gender,
        narration_audio_url=_file_url(sess.id, sess.narration_audio_path) if sess.narration_audio_path else "",
        created_at=sess.created_at,
        updated_at=sess.updated_at,
    )


def _run_multivideo_analysis_job(session_id: str) -> None:
    """Analyze every clip in the session and compute multi-video connection & sequence suggestions."""
    db = SessionLocal()
    try:
        sess = db.query(MultiVideoStory).filter(MultiVideoStory.id == session_id).first()
        if not sess:
            return
        clips = sorted(sess.clips, key=lambda c: c.order_index)
        if not clips:
            sess.status = "error"
            sess.error_message = "No uploaded videos found to analyze."
            db.commit()
            return

        sess.status = "analyzing"
        sess.progress = 5
        sess.current_stage = f"Starting AI analysis of {len(clips)} videos..."
        sess.error_message = ""
        db.commit()

        kf_dir = _session_root(session_id) / "keyframes"
        file_prefix = f"{settings.api_prefix}/multi-video/sessions/{session_id}/files"
        analyses: list[dict] = []

        for idx, clip in enumerate(clips, start=1):
            clip.upload_status = "analyzing"
            sess.current_stage = f"Analyzing Video {idx}/{len(clips)}: {clip.filename}"
            sess.progress = 10 + int(((idx - 1) / len(clips)) * 70)
            db.commit()

            an = analyze_clip_video(
                clip_id=clip.id,
                order_index=clip.order_index,
                video_path=Path(clip.file_path),
                clip_meta={
                    "filename": clip.filename,
                    "duration_sec": clip.duration_sec,
                    "fps": clip.fps,
                    "width": clip.width,
                    "height": clip.height,
                },
                keyframe_dir=kf_dir,
                file_url_prefix=file_prefix,
                video_url=_file_url(session_id, clip.file_path),
                thumbnail_url=_file_url(session_id, clip.thumbnail_path) if clip.thumbnail_path else "",
            )
            clip.analysis_json = json.dumps(an)
            clip.upload_status = "analyzed"
            analyses.append(an)
            sess.progress = 10 + int((idx / len(clips)) * 70)
            db.commit()

        sess.current_stage = "Connecting scenes & evaluating optimal narrative order..."
        sess.progress = 88
        db.commit()

        connection = analyze_all_videos_connection(analyses)
        sess.connection_json = json.dumps(connection)
        sess.combined_story_json = "{}"
        sess.narration_audio_path = ""
        sess.status = "analyzed"
        sess.progress = 100
        sess.current_stage = f"Completed analysis of all {len(clips)} videos"
        db.commit()
    except Exception as exc:
        logger.exception("Multi-video analysis failed for session %s", session_id)
        sess = db.query(MultiVideoStory).filter(MultiVideoStory.id == session_id).first()
        if sess:
            sess.status = "error"
            sess.error_message = str(exc)
            sess.current_stage = "Analysis failed"
            db.commit()
    finally:
        db.close()


@router.post("/sessions", response_model=MultiVideoSessionResponse, status_code=status.HTTP_201_CREATED)
def create_multi_video_session(
    payload: MultiVideoSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiVideoSessionResponse:
    """Create a new multi-video storytelling session."""
    sess = MultiVideoStory(owner_id=current_user.id, title=payload.title.strip())
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return _serialize_session(sess)


@router.get("/sessions", response_model=list[MultiVideoSessionResponse])
def list_multi_video_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MultiVideoSessionResponse]:
    """List multi-video sessions for the current user."""
    q = db.query(MultiVideoStory)
    if current_user.role != "admin":
        q = q.filter(MultiVideoStory.owner_id == current_user.id)
    rows = q.order_by(MultiVideoStory.created_at.desc()).all()
    return [_serialize_session(r) for r in rows]


@router.get("/sessions/{session_id}", response_model=MultiVideoSessionResponse)
def get_multi_video_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiVideoSessionResponse:
    """Retrieve full state (clips, analyses, connection, story, progress) for a session."""
    sess = _get_owned_session(db, session_id, current_user)
    return _serialize_session(sess)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_multi_video_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a multi-video session and all stored files."""
    sess = _get_owned_session(db, session_id, current_user)
    root = _session_root(session_id)
    if root.exists():
        shutil.rmtree(root, ignore_errors=True)
    db.delete(sess)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/sessions/{session_id}/videos", response_model=MultiVideoSessionResponse, status_code=status.HTTP_201_CREATED)
async def upload_multiple_videos(
    session_id: str,
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiVideoSessionResponse:
    """Upload one or more videos (appendable at any time) with format, size, and duration validation."""
    sess = _get_owned_session(db, session_id, current_user)
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Select at least one video file")

    raw_dir = _session_root(session_id) / "raw"
    thumb_dir = _session_root(session_id) / "thumbs"
    raw_dir.mkdir(parents=True, exist_ok=True)
    thumb_dir.mkdir(parents=True, exist_ok=True)

    next_order = max([c.order_index for c in sess.clips], default=0) + 1

    for upload in files:
        safe_name = Path(upload.filename or "video.mp4").name
        ext = Path(safe_name).suffix.lower()
        if ext not in _ALLOWED_VIDEO_EXT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported format '{ext}' for {safe_name}. Allowed: MP4, MOV, AVI, MKV, WEBM.",
            )

        content = await upload.read()
        if len(content) == 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"'{safe_name}' is empty")
        if len(content) > _MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"'{safe_name}' exceeds 500 MB upload limit",
            )

        clip_id = uuid4().hex
        dest = raw_dir / f"{clip_id[:8]}_{safe_name}"
        dest.write_bytes(content)

        meta = inspect_video_metadata(dest)
        if float(meta["duration_sec"]) < 0.3 or int(meta["width"]) <= 0:
            dest.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"'{safe_name}' has an unreadable or zero-duration video stream.",
            )

        thumb_path = extract_video_thumbnail(dest, thumb_dir / f"{clip_id[:8]}.jpg")

        clip = MultiVideoClip(
            id=clip_id,
            session_id=session_id,
            order_index=next_order,
            filename=safe_name,
            file_path=str(dest),
            thumbnail_path=thumb_path,
            file_size=len(content),
            duration_sec=float(meta["duration_sec"]),
            fps=float(meta["fps"]),
            width=int(meta["width"]),
            height=int(meta["height"]),
            upload_status="uploaded",
        )
        db.add(clip)
        next_order += 1

    sess.status = "uploaded"
    sess.connection_json = "{}"
    sess.combined_story_json = "{}"
    sess.narration_audio_path = ""
    sess.current_stage = "Videos uploaded — ready to analyze"
    db.commit()
    db.refresh(sess)
    return _serialize_session(sess)


@router.put("/sessions/{session_id}/reorder", response_model=MultiVideoSessionResponse)
def reorder_session_videos(
    session_id: str,
    payload: MultiVideoReorderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiVideoSessionResponse:
    """Reorder uploaded videos via drag-and-drop or after confirming AI sequence suggestion."""
    sess = _get_owned_session(db, session_id, current_user)
    clips_by_id = {c.id: c for c in sess.clips}
    if set(payload.clip_ids) != set(clips_by_id.keys()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Clip IDs must match session clips")

    ordered_analyses: list[dict] = []
    for idx, cid in enumerate(payload.clip_ids, start=1):
        clip = clips_by_id[cid]
        clip.order_index = idx
        an = json.loads(clip.analysis_json or "{}")
        if an:
            an["order_index"] = idx
            clip.analysis_json = json.dumps(an)
            ordered_analyses.append(an)

    # Refresh connection bridges to reflect new order if already analyzed
    if len(ordered_analyses) == len(sess.clips) and ordered_analyses:
        connection = analyze_all_videos_connection(ordered_analyses)
        sess.connection_json = json.dumps(connection)

    sess.combined_story_json = "{}"
    sess.narration_audio_path = ""
    db.commit()
    db.refresh(sess)
    return _serialize_session(sess)


@router.delete("/sessions/{session_id}/videos/{clip_id}", response_model=MultiVideoSessionResponse)
def remove_session_video(
    session_id: str,
    clip_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiVideoSessionResponse:
    """Remove an uploaded video clip from the session and renumber remaining clips."""
    sess = _get_owned_session(db, session_id, current_user)
    target = next((c for c in sess.clips if c.id == clip_id), None)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video clip not found")

    if target.file_path:
        Path(target.file_path).unlink(missing_ok=True)
    if target.thumbnail_path:
        Path(target.thumbnail_path).unlink(missing_ok=True)

    db.delete(target)
    db.flush()

    remaining = sorted([c for c in sess.clips if c.id != clip_id], key=lambda c: c.order_index)
    for idx, clip in enumerate(remaining, start=1):
        clip.order_index = idx

    sess.connection_json = "{}"
    sess.combined_story_json = "{}"
    sess.narration_audio_path = ""
    sess.status = "uploaded" if remaining else "draft"
    db.commit()
    db.refresh(sess)
    return _serialize_session(sess)


@router.post("/sessions/{session_id}/analyze", response_model=MultiVideoSessionResponse, status_code=status.HTTP_202_ACCEPTED)
def analyze_all_videos(
    session_id: str,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False, description="Run synchronously when true"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiVideoSessionResponse:
    """Analyze all uploaded videos independently and compute their intelligent connection map."""
    sess = _get_owned_session(db, session_id, current_user)
    if not sess.clips:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload at least one video before analyzing")

    sess.status = "analyzing"
    sess.progress = 2
    sess.current_stage = "Queued multi-video AI analysis..."
    sess.error_message = ""
    db.commit()

    if sync:
        _run_multivideo_analysis_job(session_id)
        db.refresh(sess)
    else:
        background_tasks.add_task(_run_multivideo_analysis_job, session_id)

    return _serialize_session(sess)


@router.post("/sessions/{session_id}/generate-story", response_model=MultiVideoSessionResponse)
def generate_multivideo_story(
    session_id: str,
    payload: MultiVideoGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiVideoSessionResponse:
    """Generate combined story across all videos & narrate strictly in Tamil, English, or Tanglish."""
    sess = _get_owned_session(db, session_id, current_user)
    clips = sorted(sess.clips, key=lambda c: c.order_index)
    if not clips or any(not c.analysis_json or c.analysis_json == "{}" for c in clips):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please click 'Analyze All Videos' before generating the combined story.",
        )

    connection = json.loads(sess.connection_json or "{}")
    if payload.use_ai_suggested_order and connection.get("suggested_order_ids"):
        clips_by_id = {c.id: c for c in clips}
        new_clips = [clips_by_id[cid] for cid in connection["suggested_order_ids"] if cid in clips_by_id]
        if len(new_clips) == len(clips):
            clips = new_clips
            for idx, clip in enumerate(clips, start=1):
                clip.order_index = idx
                an = json.loads(clip.analysis_json)
                an["order_index"] = idx
                clip.analysis_json = json.dumps(an)

    ordered_analyses = [json.loads(c.analysis_json) for c in clips]
    connection = analyze_all_videos_connection(ordered_analyses)
    sess.connection_json = json.dumps(connection)

    combined = generate_combined_multivideo_story(
        title=sess.title,
        ordered_analyses=ordered_analyses,
        connection=connection,
        language=payload.language,
        voice_gender=payload.voice_gender,
    )

    sess.language = payload.language
    sess.voice_gender = payload.voice_gender
    sess.combined_story_json = json.dumps(combined)

    if payload.synthesize_audio:
        spoken_script = " ".join(
            [
                combined["introduction"],
                combined["connection_bridge"],
                *[s["narration_text"] for s in combined["scenes"]],
                combined["conclusion"],
            ]
        )
        audio_stem = _session_root(session_id) / "narration" / f"story_{payload.language}_{payload.voice_gender}_{uuid4().hex[:4]}"
        audio_file = synthesize_narration_audio(
            spoken_script,
            audio_stem,
            language=payload.language,
            voice_gender=payload.voice_gender,
        )
        sess.narration_audio_path = str(audio_file)

    sess.status = "ready"
    sess.current_stage = f"Story ready ({payload.language} · {payload.voice_gender})"
    db.commit()
    db.refresh(sess)
    return _serialize_session(sess)


@router.post("/voice-preview")
def preview_tts_voice(
    payload: VoicePreviewRequest,
    _user: User = Depends(get_current_user),
) -> FileResponse:
    """Synthesize and stream a short sample preview in the selected language and voice gender."""
    preview_dir = settings.upload_dir / "multi_video" / "_voice_previews"
    stem = preview_dir / f"preview_{payload.language}_{payload.voice_gender}"
    mp3 = stem.with_suffix(".mp3")
    wav = stem.with_suffix(".wav")
    if mp3.exists():
        return FileResponse(path=str(mp3))
    if wav.exists():
        return FileResponse(path=str(wav))
    audio_file = synthesize_voice_preview(payload.language, payload.voice_gender, stem)
    return FileResponse(path=str(audio_file))


@router.get("/sessions/{session_id}/files/{file_subpath:path}")
def serve_multivideo_file(session_id: str, file_subpath: str) -> FileResponse:
    """Serve uploaded clips, thumbnails, keyframes, and synthesized narration audio."""
    root = _session_root(session_id).resolve()
    target = (root / file_subpath).resolve()
    if root not in target.parents or not target.exists() or not target.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return FileResponse(path=str(target))
