"""End-to-end async analysis pipeline orchestration service."""

from datetime import datetime, timezone
import json
from pathlib import Path
import time
from sqlalchemy.orm import Session

from app.ai.embeddings import build_shot_embeddings_and_clusters
from app.ai.sentiment import extract_emotion
from app.ai.vision_captioner import caption_keyframes_batch
from app.audio_processing.audio_analyzer import analyze_audio_segment, analyze_media_shots_audio
from app.audio_processing.narrator_tts import synthesize_narration_wav
from app.core.config import settings
from app.core.logging import setup_logging
from app.models.database import SessionLocal
from app.models.entities import AnalysisJob, MediaAsset, Project, Shot, TimelineVersion
from app.storytelling.narrator import generate_story_narration
from app.storytelling.story_engine import generate_candidate_sequences
from app.storytelling.templates import get_template
from app.video_processing.shot_analyzer import analyze_shot_frames
from app.video_processing.shot_detector import detect_shots_and_extract_keyframes

logger = setup_logging()


def _update_job(db: Session, job: AnalysisJob, status: str, progress: int, stage: str, error: str = "") -> None:
    job.status = status
    job.progress = progress
    job.current_stage = stage
    job.error_message = error
    if status in {"completed", "failed"}:
        job.finished_at = datetime.now(timezone.utc)
    db.commit()


def run_project_analysis_pipeline(project_id: str, job_id: str) -> None:
    """Execute shot detection, audio/visual analysis, clustering, and story sequencing."""
    start_ts = time.perf_counter()
    db = SessionLocal()
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if not project or not job:
            return

        project.status = "analyzing"
        _update_job(db, job, "running", 10, "Detecting shot boundaries & keyframes")

        # Clear previous shots & AI-generated timelines on re-analysis
        db.query(Shot).filter(Shot.project_id == project_id).delete()
        db.query(TimelineVersion).filter(TimelineVersion.project_id == project_id).delete()
        db.commit()

        assets = db.query(MediaAsset).filter(MediaAsset.project_id == project_id).order_by(MediaAsset.created_at).all()
        video_assets = [a for a in assets if a.media_type == "video"]
        audio_assets = [a for a in assets if a.media_type == "audio"]

        if not video_assets:
            _update_job(db, job, "failed", 100, "failed", "Upload at least one video clip before running analysis.")
            project.status = "error"
            db.commit()
            return

        keyframe_dir = settings.upload_dir / project_id / "keyframes"
        shot_counter = 1
        raw_shot_dicts: list[dict] = []

        # Optional standalone audio track BPM hint
        music_bpm_hint = 0.0
        if audio_assets:
            audio_meta = analyze_audio_segment(Path(audio_assets[0].file_path))
            music_bpm_hint = audio_meta.bpm

        total_videos = len(video_assets)
        for v_idx, asset in enumerate(video_assets):
            detected = detect_shots_and_extract_keyframes(
                video_path=Path(asset.file_path),
                keyframe_dir=keyframe_dir,
                asset_id=asset.id,
                starting_index=shot_counter,
            )
            shot_counter += len(detected)
            if not detected:
                continue

            _update_job(db, job, "running", 22, f"Analyzing visual frames ({len(detected)} shots)")
            vis_list = [analyze_shot_frames(d.sampled_frames) for d in detected]

            _update_job(db, job, "running", 38, f"Captioning video scenes with BLIP ({len(detected)} shots)")
            cap_inputs = [
                {
                    "keyframe_path": d.keyframe_path,
                    "shot_type": v.shot_type,
                    "camera_movement": v.camera_movement,
                    "faces_count": v.faces_count,
                    "mean_brightness": v.mean_brightness,
                    "motion_energy": v.motion_energy,
                }
                for d, v in zip(detected, vis_list)
            ]
            cap_list = caption_keyframes_batch(cap_inputs, use_blip=settings.enable_hf_models)

            _update_job(db, job, "running", 54, f"Transcribing speaker audio with Whisper ({asset.filename})")
            shot_windows = [(d.start_time, d.end_time) for d in detected]
            motion_hints = [v.motion_energy for v in vis_list]
            aud_list = analyze_media_shots_audio(
                media_path=Path(asset.file_path),
                shot_windows=shot_windows,
                motion_hints=motion_hints,
                enable_whisper=settings.enable_hf_models,
            )

            for dshot, vis, cap, aud in zip(detected, vis_list, cap_list, aud_list):
                effective_bpm = music_bpm_hint or aud.bpm
                emo = extract_emotion(
                    transcript=aud.transcript,
                    caption=cap.caption,
                    motion_energy=vis.motion_energy,
                    mean_brightness=vis.mean_brightness,
                    audio_type=aud.audio_type,
                )

                raw_shot_dicts.append(
                    {
                        "asset_id": asset.id,
                        "shot_index": dshot.shot_index,
                        "start_time": dshot.start_time,
                        "end_time": dshot.end_time,
                        "duration_sec": dshot.duration_sec,
                        "keyframe_path": dshot.keyframe_path,
                        "shot_type": vis.shot_type,
                        "camera_movement": vis.camera_movement,
                        "subject": cap.subject,
                        "caption": cap.caption,
                        "tags": cap.tags,
                        "blur_score": vis.blur_score,
                        "exposure_score": vis.exposure_score,
                        "shakiness_score": vis.shakiness_score,
                        "faces_count": vis.faces_count,
                        "quality_score": vis.quality_score,
                        "audio_type": aud.audio_type,
                        "bpm": effective_bpm,
                        "emotion": emo.emotion,
                        "transcript": aud.transcript,
                        "is_weak": vis.is_weak,
                        "weak_reason": vis.weak_reason,
                    }
                )

            pct = 15 + int(((v_idx + 1) / total_videos) * 45)
            _update_job(db, job, "running", pct, f"Analyzed video {v_idx + 1}/{total_videos}")

        _update_job(db, job, "running", 70, "Building multimodal embeddings & clustering shots")
        embeddings, clusters, redundant_flags = build_shot_embeddings_and_clusters(raw_shot_dicts)

        shot_models: list[Shot] = []
        for idx, rec in enumerate(raw_shot_dicts):
            shot_row = Shot(
                project_id=project_id,
                asset_id=rec["asset_id"],
                shot_index=rec["shot_index"],
                start_time=rec["start_time"],
                end_time=rec["end_time"],
                duration_sec=rec["duration_sec"],
                keyframe_path=rec["keyframe_path"],
                shot_type=rec["shot_type"],
                camera_movement=rec["camera_movement"],
                subject=rec["subject"],
                caption=rec["caption"],
                tags_json=json.dumps(rec["tags"]),
                blur_score=rec["blur_score"],
                exposure_score=rec["exposure_score"],
                shakiness_score=rec["shakiness_score"],
                faces_count=rec["faces_count"],
                quality_score=rec["quality_score"],
                audio_type=rec["audio_type"],
                bpm=rec["bpm"],
                emotion=rec["emotion"],
                transcript=rec["transcript"],
                cluster_id=clusters[idx] if idx < len(clusters) else 0,
                is_weak=rec["is_weak"],
                weak_reason=rec["weak_reason"],
                is_redundant=redundant_flags[idx] if idx < len(redundant_flags) else False,
                embedding_json=json.dumps(embeddings[idx] if idx < len(embeddings) else []),
            )
            db.add(shot_row)
            shot_models.append(shot_row)

        db.commit()
        for s in shot_models:
            db.refresh(s)

        _update_job(db, job, "running", 82, "Optimizing story sequence & transitions")
        shot_payloads = [
            {
                "id": s.id,
                "shot_index": s.shot_index,
                "start_time": s.start_time,
                "end_time": s.end_time,
                "duration_sec": s.duration_sec,
                "shot_type": s.shot_type,
                "camera_movement": s.camera_movement,
                "subject": s.subject,
                "caption": s.caption,
                "tags": json.loads(s.tags_json or "[]"),
                "quality_score": s.quality_score,
                "exposure_score": s.exposure_score,
                "faces_count": s.faces_count,
                "audio_type": s.audio_type,
                "bpm": s.bpm,
                "emotion": s.emotion,
                "transcript": s.transcript,
                "cluster_id": s.cluster_id,
                "is_weak": s.is_weak,
                "is_redundant": s.is_redundant,
                "embedding": json.loads(s.embedding_json),
            }
            for s in shot_models
        ]
        shots_by_id = {s["id"]: s for s in shot_payloads}

        candidates = generate_candidate_sequences(shot_payloads, project.template)
        # Persist assigned story_role back to Shot rows from candidate 1
        if candidates:
            role_by_id = {it["shot_id"]: it["story_role"] for it in candidates[0]["items"]}
            for s in shot_models:
                if s.id in role_by_id:
                    s.story_role = role_by_id[s.id]
                    shots_by_id[s.id]["story_role"] = role_by_id[s.id]

        _update_job(db, job, "running", 92, "Generating story narration & voiceover")
        audio_out_dir = settings.upload_dir / project_id / "narration"
        default_tone = get_template(project.template).default_tone

        for cand in candidates:
            lines_by_id, full_script = generate_story_narration(
                project_title=project.title,
                project_description=project.description,
                template_key=cand["template"],
                tone=default_tone,
                ordered_items=cand["items"],
                shots_by_id=shots_by_id,
            )
            for it in cand["items"]:
                it["narration_line"] = lines_by_id.get(it["shot_id"], "")

            # Save default narration lines onto Shot rows from the primary sequence
            if cand["version_number"] == 1:
                for s in shot_models:
                    if s.id in lines_by_id:
                        s.narration_line = lines_by_id[s.id]

            wav_path_str = ""
            if cand["version_number"] == 1 and lines_by_id:
                spoken_body = " ".join(
                    lines_by_id[it["shot_id"]]
                    for it in cand["items"]
                    if it.get("included", True) and it["shot_id"] in lines_by_id
                )
                wav_file = synthesize_narration_wav(
                    spoken_body,
                    audio_out_dir / f"story_v{cand['version_number']}.wav",
                )
                wav_path_str = str(wav_file)

            tv = TimelineVersion(
                project_id=project_id,
                version_number=cand["version_number"],
                label=cand["label"],
                template=cand["template"],
                overall_score=cand["overall_score"],
                score_breakdown_json=json.dumps(cand["score_breakdown"]),
                items_json=json.dumps(cand["items"]),
                narration_tone=default_tone,
                narration_script=full_script,
                narration_audio_path=wav_path_str,
            )
            db.add(tv)

        elapsed = round(time.perf_counter() - start_ts, 2)
        project.status = "ready"
        project.processing_time_sec = elapsed
        _update_job(db, job, "completed", 100, "Analysis complete")
        logger.info("Completed analysis for project %s in %.2fs (%d shots)", project_id, elapsed, len(shot_models))

    except Exception as exc:
        logger.exception("Pipeline failed for project %s", project_id)
        if "job" in locals() and job is not None:
            _update_job(db, job, "failed", 100, "failed", str(exc))
        if "project" in locals() and project is not None:
            project.status = "error"
            db.commit()
    finally:
        db.close()
