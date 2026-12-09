"""Project, batch upload, analysis, timeline editing, proxy render, and export routes."""

import json
from pathlib import Path
import shutil
from uuid import uuid4
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session

from app.audio_processing.narrator_tts import synthesize_narration_wav
from app.core.config import settings
from app.core.security import get_current_user
from app.models.database import get_db
from app.models.entities import AnalysisJob, MediaAsset, Project, Shot, TimelineVersion, User
from app.schemas.project import (
    JobStatusResponse,
    MediaAssetResponse,
    NarrateRequest,
    ProjectCreate,
    ProjectDetailResponse,
    ProjectResponse,
    RescoreRequest,
    SequenceGenerateRequest,
    ShotResponse,
    TimelineItem,
    TimelineVersionResponse,
)
from app.services.pipeline_service import run_project_analysis_pipeline
from app.storytelling.narrator import export_narration_srt, generate_story_narration
from app.storytelling.story_engine import generate_candidate_sequences, score_timeline
from app.storytelling.templates import TEMPLATES, VISUAL_STYLES
from app.storytelling.transitions import recommend_transition
from app.video_processing.exporter import export_cmx3600_edl, export_fcpxml_xmeml
from app.video_processing.pdf_report import generate_storyboard_pdf
from app.video_processing.proxy_renderer import render_proxy_video
from app.video_processing.shot_detector import inspect_video_metadata

router = APIRouter(prefix="/projects", tags=["projects"])

_ALLOWED_VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
_ALLOWED_AUDIO_EXT = {".wav", ".mp3", ".aac", ".m4a"}


def _get_owned_project(db: Session, project_id: str, user: User) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    if project.owner_id != user.id and user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to project")
    return project


def _media_url(project_id: str, abs_path: str) -> str:
    if not abs_path:
        return ""
    rel = Path(abs_path).resolve().relative_to((settings.upload_dir / project_id).resolve())
    return f"{settings.api_prefix}/projects/{project_id}/files/{rel.as_posix()}"


def _serialize_asset(a: MediaAsset) -> MediaAssetResponse:
    return MediaAssetResponse(
        id=a.id,
        project_id=a.project_id,
        filename=a.filename,
        media_type=a.media_type,
        file_size=a.file_size,
        duration_sec=a.duration_sec,
        fps=a.fps,
        width=a.width,
        height=a.height,
        stream_url=_media_url(a.project_id, a.file_path),
        created_at=a.created_at,
    )


def _serialize_shot(s: Shot) -> ShotResponse:
    return ShotResponse(
        id=s.id,
        project_id=s.project_id,
        asset_id=s.asset_id,
        shot_index=s.shot_index,
        start_time=s.start_time,
        end_time=s.end_time,
        duration_sec=s.duration_sec,
        keyframe_url=_media_url(s.project_id, s.keyframe_path),
        shot_type=s.shot_type,
        camera_movement=s.camera_movement,
        subject=s.subject,
        caption=s.caption,
        narration_line=s.narration_line or "",
        tags=json.loads(s.tags_json or "[]"),
        blur_score=s.blur_score,
        exposure_score=s.exposure_score,
        shakiness_score=s.shakiness_score,
        faces_count=s.faces_count,
        quality_score=s.quality_score,
        audio_type=s.audio_type,
        bpm=s.bpm,
        emotion=s.emotion,
        transcript=s.transcript,
        story_role=s.story_role,
        cluster_id=s.cluster_id,
        is_weak=s.is_weak,
        weak_reason=s.weak_reason,
        is_redundant=s.is_redundant,
    )


def _serialize_timeline(tv: TimelineVersion) -> TimelineVersionResponse:
    return TimelineVersionResponse(
        id=tv.id,
        project_id=tv.project_id,
        version_number=tv.version_number,
        label=tv.label,
        template=tv.template,
        overall_score=tv.overall_score,
        score_breakdown=json.loads(tv.score_breakdown_json or "{}"),
        items=[TimelineItem(**item) for item in json.loads(tv.items_json or "[]")],
        narration_tone=tv.narration_tone or "cinematic",
        narration_script=tv.narration_script or "",
        narration_audio_url=_media_url(tv.project_id, tv.narration_audio_path) if tv.narration_audio_path else "",
        proxy_video_url=_media_url(tv.project_id, tv.proxy_video_path) if tv.proxy_video_path else "",
        created_at=tv.created_at,
    )


def _shots_map_for_narration(shots: list[Shot]) -> dict[str, dict]:
    return {
        s.id: {
            "id": s.id,
            "shot_index": s.shot_index,
            "duration_sec": s.duration_sec,
            "shot_type": s.shot_type,
            "camera_movement": s.camera_movement,
            "subject": s.subject,
            "caption": s.caption,
            "narration_line": s.narration_line or "",
            "tags": json.loads(s.tags_json or "[]"),
            "quality_score": s.quality_score,
            "exposure_score": s.exposure_score,
            "faces_count": s.faces_count,
            "audio_type": s.audio_type,
            "bpm": s.bpm,
            "emotion": s.emotion,
            "transcript": s.transcript,
            "story_role": s.story_role,
            "cluster_id": s.cluster_id,
            "is_weak": s.is_weak,
            "is_redundant": s.is_redundant,
            "embedding": json.loads(s.embedding_json or "[]"),
        }
        for s in shots
    }


def _serialize_job(job: AnalysisJob) -> JobStatusResponse:
    return JobStatusResponse(
        id=job.id,
        project_id=job.project_id,
        status=job.status,
        progress=job.progress,
        current_stage=job.current_stage,
        error_message=job.error_message,
        started_at=job.started_at,
        finished_at=job.finished_at,
    )


@router.get("/templates")
def list_narrative_templates() -> list[dict]:
    """Return available storytelling narrative templates."""
    return [
        {
            "key": t.key,
            "name": t.name,
            "description": t.description,
            "vibe": t.vibe,
            "default_tone": t.default_tone,
            "roles": t.roles,
        }
        for t in TEMPLATES.values()
    ]


@router.get("/styles")
def list_visual_styles() -> list[dict]:
    """Return available visual color-grade styles for preview and proxy rendering."""
    return [{"key": k, **v} for k, v in VISUAL_STYLES.items()]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    """Create a new storytelling project."""
    project = Project(
        owner_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        template=payload.template if payload.template in TEMPLATES else "intro_buildup_climax_resolution",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectResponse(
        id=project.id,
        owner_id=project.owner_id,
        title=project.title,
        description=project.description,
        template=project.template,
        status=project.status,
        processing_time_sec=project.processing_time_sec,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectResponse]:
    """List projects owned by the current user (or all for admin)."""
    query = db.query(Project)
    if current_user.role != "admin":
        query = query.filter(Project.owner_id == current_user.id)
    projects = query.order_by(Project.created_at.desc()).all()
    return [
        ProjectResponse(
            id=p.id,
            owner_id=p.owner_id,
            title=p.title,
            description=p.description,
            template=p.template,
            status=p.status,
            processing_time_sec=p.processing_time_sec,
            created_at=p.created_at,
            updated_at=p.updated_at,
            assets_count=len(p.assets),
            shots_count=len(p.shots),
        )
        for p in projects
    ]


@router.get("/{project_id}", response_model=ProjectDetailResponse)
def get_project_detail(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectDetailResponse:
    """Fetch complete project workspace data including shots and timeline versions."""
    p = _get_owned_project(db, project_id, current_user)
    latest_job = (
        db.query(AnalysisJob)
        .filter(AnalysisJob.project_id == project_id)
        .order_by(AnalysisJob.started_at.desc())
        .first()
    )
    versions = sorted(p.timeline_versions, key=lambda v: v.version_number, reverse=True)
    shots = sorted(p.shots, key=lambda s: s.shot_index)

    return ProjectDetailResponse(
        id=p.id,
        owner_id=p.owner_id,
        title=p.title,
        description=p.description,
        template=p.template,
        status=p.status,
        processing_time_sec=p.processing_time_sec,
        created_at=p.created_at,
        updated_at=p.updated_at,
        assets_count=len(p.assets),
        shots_count=len(shots),
        assets=[_serialize_asset(a) for a in p.assets],
        shots=[_serialize_shot(s) for s in shots],
        timeline_versions=[_serialize_timeline(tv) for tv in versions],
        latest_job=_serialize_job(latest_job) if latest_job else None,
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a project and its uploaded media assets (GDPR user-owned cleanup)."""
    project = _get_owned_project(db, project_id, current_user)
    proj_dir = settings.upload_dir / project_id
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)
    db.delete(project)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/upload", response_model=list[MediaAssetResponse], status_code=status.HTTP_201_CREATED)
async def upload_project_clips(
    project_id: str,
    files: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MediaAssetResponse]:
    """Batch upload video (MP4/MOV/MKV/AVI/WEBM) or audio clips into a project."""
    _get_owned_project(db, project_id, current_user)
    raw_dir = settings.upload_dir / project_id / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    saved_assets: list[MediaAsset] = []
    for upload in files:
        safe_name = Path(upload.filename or "clip.mp4").name
        ext = Path(safe_name).suffix.lower()
        if ext in _ALLOWED_VIDEO_EXT:
            media_type = "video"
        elif ext in _ALLOWED_AUDIO_EXT:
            media_type = "audio"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format: {safe_name}. Allowed: MP4, MOV, MKV, AVI, WEBM, WAV, MP3.",
            )

        dest = raw_dir / f"{uuid4().hex[:8]}_{safe_name}"
        content = await upload.read()
        dest.write_bytes(content)

        meta = inspect_video_metadata(dest) if media_type == "video" else {"fps": 0.0, "width": 0, "height": 0, "duration_sec": 0.0}
        asset = MediaAsset(
            project_id=project_id,
            filename=safe_name,
            file_path=str(dest),
            media_type=media_type,
            file_size=len(content),
            duration_sec=float(meta["duration_sec"]),
            fps=float(meta["fps"]),
            width=int(meta["width"]),
            height=int(meta["height"]),
        )
        db.add(asset)
        saved_assets.append(asset)

    db.commit()
    for a in saved_assets:
        db.refresh(a)
    return [_serialize_asset(a) for a in saved_assets]


@router.post("/{project_id}/analyze", response_model=JobStatusResponse, status_code=status.HTTP_202_ACCEPTED)
def start_analysis(
    project_id: str,
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False, description="Run synchronously when true"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobStatusResponse:
    """Queue or execute the multimodal shot analysis and story sequencing pipeline."""
    project = _get_owned_project(db, project_id, current_user)
    if not project.assets:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload media clips before analyzing")

    job = AnalysisJob(project_id=project_id, status="queued", progress=0, current_stage="queued")
    db.add(job)
    db.commit()
    db.refresh(job)

    if sync:
        run_project_analysis_pipeline(project_id, job.id)
        db.refresh(job)
    else:
        background_tasks.add_task(run_project_analysis_pipeline, project_id, job.id)

    return _serialize_job(job)


@router.get("/{project_id}/jobs/{job_id}", response_model=JobStatusResponse)
def get_job_status(
    project_id: str,
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobStatusResponse:
    """Poll background analysis job progress."""
    _get_owned_project(db, project_id, current_user)
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.project_id == project_id).first()
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return _serialize_job(job)


@router.post("/{project_id}/sequences", response_model=list[TimelineVersionResponse])
def regenerate_sequences(
    project_id: str,
    payload: SequenceGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TimelineVersionResponse]:
    """Regenerate AI candidate sequences for a different narrative template."""
    project = _get_owned_project(db, project_id, current_user)
    shots = db.query(Shot).filter(Shot.project_id == project_id).order_by(Shot.shot_index).all()
    if not shots:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Run video analysis first")

    project.template = payload.template if payload.template in TEMPLATES else project.template
    shots_by_id = _shots_map_for_narration(shots)
    candidates = generate_candidate_sequences(list(shots_by_id.values()), project.template)
    max_ver = max([tv.version_number for tv in project.timeline_versions], default=0)

    created: list[TimelineVersion] = []
    tpl_tone = TEMPLATES[project.template].default_tone
    for offset, cand in enumerate(candidates, start=1):
        lines_by_id, full_script = generate_story_narration(
            project_title=project.title,
            project_description=project.description,
            template_key=project.template,
            tone=tpl_tone,
            ordered_items=cand["items"],
            shots_by_id=shots_by_id,
        )
        for it in cand["items"]:
            it["narration_line"] = lines_by_id.get(it["shot_id"], "")

        tv = TimelineVersion(
            project_id=project_id,
            version_number=max_ver + offset,
            label=f"{cand['label']} ({TEMPLATES[project.template].name})",
            template=project.template,
            overall_score=cand["overall_score"],
            score_breakdown_json=json.dumps(cand["score_breakdown"]),
            items_json=json.dumps(cand["items"]),
            narration_tone=tpl_tone,
            narration_script=full_script,
        )
        db.add(tv)
        created.append(tv)

    db.commit()
    for tv in created:
        db.refresh(tv)
    return [_serialize_timeline(tv) for tv in created]


@router.post("/{project_id}/rescore")
def rescore_custom_timeline(
    project_id: str,
    payload: RescoreRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Re-score user drag-and-drop timeline edits immediately and optionally save a new version."""
    project = _get_owned_project(db, project_id, current_user)
    template_key = payload.template or project.template
    shots = db.query(Shot).filter(Shot.project_id == project_id).all()
    shots_by_id = {
        s.id: {
            "id": s.id,
            "shot_index": s.shot_index,
            "duration_sec": s.duration_sec,
            "shot_type": s.shot_type,
            "camera_movement": s.camera_movement,
            "quality_score": s.quality_score,
            "exposure_score": s.exposure_score,
            "audio_type": s.audio_type,
            "bpm": s.bpm,
            "emotion": s.emotion,
            "cluster_id": s.cluster_id,
            "story_role": s.story_role,
            "is_weak": s.is_weak,
            "is_redundant": s.is_redundant,
            "embedding": json.loads(s.embedding_json or "[]"),
        }
        for s in shots
    }

    updated_items: list[dict] = []
    prev_shot: dict | None = None
    for idx, item in enumerate(payload.items, start=1):
        d = item.model_dump()
        d["order_index"] = idx
        curr_shot = shots_by_id.get(item.shot_id)
        if curr_shot:
            curr_with_role = {**curr_shot, "story_role": item.story_role}
            rec_trans, reason, warning = recommend_transition(prev_shot if item.included else None, curr_with_role)
            if not d.get("transition_in"):
                d["transition_in"] = rec_trans
            d["transition_reason"] = reason
            d["continuity_warning"] = warning
            if item.included:
                prev_shot = curr_with_role
        updated_items.append(d)

    overall, breakdown = score_timeline(shots_by_id, updated_items, template_key)
    shots_narration_map = _shots_map_for_narration(shots)
    custom_lines = {
        it["shot_id"]: it["narration_line"]
        for it in updated_items
        if it.get("narration_line", "").strip()
    }
    lines_by_id, full_script = generate_story_narration(
        project_title=project.title,
        project_description=project.description,
        template_key=template_key,
        tone="cinematic",
        ordered_items=updated_items,
        shots_by_id=shots_narration_map,
        custom_lines=custom_lines or None,
    )
    for it in updated_items:
        if not it.get("narration_line"):
            it["narration_line"] = lines_by_id.get(it["shot_id"], "")

    saved_version = None
    if payload.save_version:
        max_ver = max([tv.version_number for tv in project.timeline_versions], default=0)
        tv = TimelineVersion(
            project_id=project_id,
            version_number=max_ver + 1,
            label=payload.label,
            template=template_key,
            overall_score=overall,
            score_breakdown_json=json.dumps(breakdown),
            items_json=json.dumps(updated_items),
            narration_tone="cinematic",
            narration_script=full_script,
        )
        db.add(tv)
        db.commit()
        db.refresh(tv)
        saved_version = _serialize_timeline(tv).model_dump()

    return {
        "overall_score": overall,
        "score_breakdown": breakdown,
        "items": updated_items,
        "narration_script": full_script,
        "saved_version": saved_version,
    }


@router.post("/{project_id}/narrate", response_model=TimelineVersionResponse)
def narrate_project_story(
    project_id: str,
    payload: NarrateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TimelineVersionResponse:
    """Generate or update story narration in the selected tone and synthesize WAV voiceover."""
    project = _get_owned_project(db, project_id, current_user)
    tv = _resolve_timeline(project, payload.version_id)
    shots = db.query(Shot).filter(Shot.project_id == project_id).all()
    shots_by_id = _shots_map_for_narration(shots)
    items = json.loads(tv.items_json or "[]")

    lines_by_id, full_script = generate_story_narration(
        project_title=project.title,
        project_description=project.description,
        template_key=tv.template,
        tone=payload.tone,
        ordered_items=items,
        shots_by_id=shots_by_id,
        custom_lines=payload.custom_lines,
    )
    for it in items:
        if it["shot_id"] in lines_by_id:
            it["narration_line"] = lines_by_id[it["shot_id"]]

    for s in shots:
        if s.id in lines_by_id:
            s.narration_line = lines_by_id[s.id]

    tv.items_json = json.dumps(items)
    tv.narration_tone = payload.tone
    tv.narration_script = full_script

    if payload.synthesize_audio and lines_by_id:
        spoken_body = " ".join(
            lines_by_id[it["shot_id"]]
            for it in items
            if it.get("included", True) and it["shot_id"] in lines_by_id
        )
        wav_path = settings.upload_dir / project_id / "narration" / f"story_v{tv.version_number}_{payload.tone}.wav"
        synthesize_narration_wav(spoken_body, wav_path)
        tv.narration_audio_path = str(wav_path)

    db.commit()
    db.refresh(tv)
    return _serialize_timeline(tv)


def _resolve_timeline(project: Project, version_id: str | None) -> TimelineVersion:
    if not project.timeline_versions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No timeline sequence exists yet")
    if version_id:
        for tv in project.timeline_versions:
            if tv.id == version_id:
                return tv
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timeline version not found")
    return sorted(project.timeline_versions, key=lambda v: v.version_number, reverse=True)[0]


def _collect_ordered_clip_data(project: Project, tv: TimelineVersion) -> list[dict]:
    shots_by_id = {s.id: s for s in project.shots}
    assets_by_id = {a.id: a for a in project.assets}
    items = json.loads(tv.items_json or "[]")
    ordered: list[dict] = []
    for item in items:
        shot = shots_by_id.get(item["shot_id"])
        if not shot:
            continue
        asset = assets_by_id.get(shot.asset_id)
        ordered.append(
            {
                **item,
                "start_time": shot.start_time,
                "end_time": shot.end_time,
                "duration_sec": shot.duration_sec,
                "duration": item.get("recommended_duration", shot.duration_sec),
                "filename": asset.filename if asset else "clip.mp4",
                "video_path": asset.file_path if asset else "",
                "keyframe_path": shot.keyframe_path,
                "shot_type": shot.shot_type,
                "camera_movement": shot.camera_movement,
                "emotion": shot.emotion,
                "quality_score": shot.quality_score,
                "caption": shot.caption,
                "narration_line": item.get("narration_line") or shot.narration_line or shot.caption,
            }
        )
    return ordered


@router.post("/{project_id}/proxy-render")
def render_project_proxy(
    project_id: str,
    version_id: str | None = Query(default=None),
    visual_style: str = Query(default="natural"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Render a low-resolution proxy preview MP4 for the selected timeline version."""
    project = _get_owned_project(db, project_id, current_user)
    tv = _resolve_timeline(project, version_id)
    clip_data = _collect_ordered_clip_data(project, tv)
    safe_style = visual_style if visual_style in VISUAL_STYLES else "natural"
    out_path = settings.upload_dir / project_id / "exports" / f"proxy_v{tv.version_number}_{safe_style}.mp4"
    render_proxy_video(out_path, clip_data, visual_style=safe_style)
    tv.proxy_video_path = str(out_path)
    db.commit()
    return {"proxy_video_url": _media_url(project_id, str(out_path)), "version_id": tv.id, "visual_style": safe_style}


@router.get("/{project_id}/export/edl")
def export_edl(
    project_id: str,
    version_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlainTextResponse:
    """Export timeline edit decision list in CMX 3600 EDL format."""
    project = _get_owned_project(db, project_id, current_user)
    tv = _resolve_timeline(project, version_id)
    clip_data = _collect_ordered_clip_data(project, tv)
    edl_text = export_cmx3600_edl(project.title, clip_data)
    return PlainTextResponse(
        content=edl_text,
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{project.id[:8]}_timeline.edl"'},
    )


@router.get("/{project_id}/export/xml")
def export_xml(
    project_id: str,
    version_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Export timeline in Premiere / Final Cut Pro xmeml XML format."""
    project = _get_owned_project(db, project_id, current_user)
    tv = _resolve_timeline(project, version_id)
    clip_data = _collect_ordered_clip_data(project, tv)
    xml_text = export_fcpxml_xmeml(project.title, clip_data)
    return Response(
        content=xml_text,
        media_type="application/xml",
        headers={"Content-Disposition": f'attachment; filename="{project.id[:8]}_timeline.xml"'},
    )


@router.get("/{project_id}/export/pdf")
def export_storyboard_pdf(
    project_id: str,
    version_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Generate and download a visual Storyboard PDF with keyframes and captions."""
    project = _get_owned_project(db, project_id, current_user)
    tv = _resolve_timeline(project, version_id)
    clip_data = _collect_ordered_clip_data(project, tv)
    pdf_path = settings.upload_dir / project_id / "exports" / f"storyboard_v{tv.version_number}.pdf"
    generate_storyboard_pdf(
        output_path=pdf_path,
        project_title=project.title,
        template=TEMPLATES.get(tv.template, TEMPLATES["intro_buildup_climax_resolution"]).name,
        overall_score=tv.overall_score,
        score_breakdown=json.loads(tv.score_breakdown_json or "{}"),
        ordered_shots=clip_data,
    )
    return FileResponse(path=str(pdf_path), media_type="application/pdf", filename=f"{project.title}_storyboard.pdf")


@router.get("/{project_id}/export/srt")
def export_srt(
    project_id: str,
    version_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlainTextResponse:
    """Export synchronized story narration subtitles in SRT format."""
    project = _get_owned_project(db, project_id, current_user)
    tv = _resolve_timeline(project, version_id)
    items = json.loads(tv.items_json or "[]")
    shots_by_id = _shots_map_for_narration(project.shots)
    srt_text = export_narration_srt(items, shots_by_id)
    return PlainTextResponse(
        content=srt_text,
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{project.id[:8]}_narration.srt"'},
    )


@router.get("/{project_id}/export/script")
def export_script(
    project_id: str,
    version_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlainTextResponse:
    """Export full AI-generated story narration script as plain text."""
    project = _get_owned_project(db, project_id, current_user)
    tv = _resolve_timeline(project, version_id)
    return PlainTextResponse(
        content=tv.narration_script or "",
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{project.id[:8]}_story_script.txt"'},
    )


@router.get("/{project_id}/files/{file_subpath:path}")
def serve_project_file(project_id: str, file_subpath: str) -> FileResponse:
    """Serve project keyframes, uploaded video clips, or rendered proxy previews."""
    proj_root = (settings.upload_dir / project_id).resolve()
    target = (proj_root / file_subpath).resolve()
    if proj_root not in target.parents or not target.exists() or not target.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return FileResponse(path=str(target))
