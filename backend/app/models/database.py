"""SQLAlchemy database engine, session management, and lightweight column migration."""

from collections.abc import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_sqlite_columns() -> None:
    """Safely add newly introduced columns on existing SQLite databases."""
    if not settings.database_url.startswith("sqlite"):
        return
    migrations = {
        "shots": [("narration_line", "TEXT DEFAULT ''")],
        "timeline_versions": [
            ("narration_tone", "VARCHAR(32) DEFAULT 'cinematic'"),
            ("narration_script", "TEXT DEFAULT ''"),
            ("narration_audio_path", "TEXT DEFAULT ''"),
        ],
        "multi_video_stories": [
            ("progress", "INTEGER DEFAULT 0"),
            ("current_stage", "VARCHAR(120) DEFAULT 'Ready to upload'"),
            ("error_message", "TEXT DEFAULT ''"),
        ],
    }
    with engine.begin() as conn:
        for table, cols in migrations.items():
            existing = {row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()}
            for col_name, col_def in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))


def init_db() -> None:
    """Create all database tables and apply lightweight schema updates."""
    from app.models import entities  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
