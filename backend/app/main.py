"""FastAPI application entrypoint with database initialization and demo account seeding."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.multi_video import router as multi_video_router
from app.api.projects import router as projects_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.security import hash_password
from app.models.database import SessionLocal, init_db
from app.models.entities import User

logger = setup_logging()


def _seed_demo_users() -> None:
    """Create default demo creator and admin accounts if absent."""
    db = SessionLocal()
    try:
        defaults = [
            ("creator@storystudio.ai", "Demo Creator", "creator123", "creator"),
            ("admin@storystudio.ai", "Studio Admin", "admin123", "admin"),
        ]
        for email, full_name, password, role in defaults:
            if db.query(User).filter(User.email == email).first() is None:
                db.add(
                    User(
                        email=email,
                        full_name=full_name,
                        password_hash=hash_password(password),
                        role=role,
                    )
                )
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    _seed_demo_users()
    logger.info("Initialized %s (%s)", settings.app_name, settings.app_env)
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    application = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get(f"{settings.api_prefix}/health", tags=["health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    application.include_router(auth_router, prefix=settings.api_prefix)
    application.include_router(projects_router, prefix=settings.api_prefix)
    application.include_router(multi_video_router, prefix=settings.api_prefix)
    application.include_router(admin_router, prefix=settings.api_prefix)

    # Optional single-origin deployment: serve built React SPA if frontend/dist exists
    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if frontend_dist.exists() and (frontend_dist / "index.html").exists():
        assets_dir = frontend_dist / "assets"
        if assets_dir.exists():
            application.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @application.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            target = (frontend_dist / full_path).resolve()
            if full_path and frontend_dist.resolve() in target.parents and target.is_file():
                return FileResponse(str(target))
            return FileResponse(str(frontend_dist / "index.html"))

    return application


app = create_app()
