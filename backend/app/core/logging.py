"""Centralized logging configuration."""

import logging


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure root logger and return the application logger."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("ai_video_storytelling")
