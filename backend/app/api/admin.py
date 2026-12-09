"""Admin analytics, template usage, job queue, and storage monitoring routes."""

from collections import Counter
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import require_admin
from app.models.database import get_db
from app.models.entities import AnalysisJob, MediaAsset, Project, Shot, User
from app.schemas.project import AdminAnalyticsResponse, JobStatusResponse

router = APIRouter(prefix="/admin", tags=["admin"])


def _folder_size_mb(root_dir) -> float:
    total = 0
    if root_dir.exists():
        for p in root_dir.rglob("*"):
            if p.is_file():
                total += p.stat().st_size
    return round(total / (1024 * 1024), 2)


@router.get("/analytics", response_model=AdminAnalyticsResponse)
def get_admin_analytics(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminAnalyticsResponse:
    """Return system analytics, storage metrics, and recent job queue state."""
    total_users = db.query(User).count()
    projects = db.query(Project).all()
    total_assets = db.query(MediaAsset).count()
    total_shots = db.query(Shot).count()

    proc_times = [p.processing_time_sec for p in projects if p.processing_time_sec > 0]
    avg_proc = round(sum(proc_times) / len(proc_times), 2) if proc_times else 0.0

    tpl_counts = Counter(p.template for p in projects)
    most_used = [{"template": tpl, "count": cnt} for tpl, cnt in tpl_counts.most_common(5)]

    recent_jobs = db.query(AnalysisJob).order_by(AnalysisJob.started_at.desc()).limit(15).all()

    return AdminAnalyticsResponse(
        total_users=total_users,
        total_projects=len(projects),
        total_assets=total_assets,
        total_shots=total_shots,
        avg_processing_time_sec=avg_proc,
        storage_used_mb=_folder_size_mb(settings.upload_dir),
        most_used_templates=most_used,
        recent_jobs=[
            JobStatusResponse(
                id=j.id,
                project_id=j.project_id,
                status=j.status,
                progress=j.progress,
                current_stage=j.current_stage,
                error_message=j.error_message,
                started_at=j.started_at,
                finished_at=j.finished_at,
            )
            for j in recent_jobs
        ],
    )
