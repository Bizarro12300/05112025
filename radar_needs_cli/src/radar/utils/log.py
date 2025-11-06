"""Logging configuration."""
import sys
from pathlib import Path

from loguru import logger

from radar.config import get_settings


def setup_logging() -> None:
    """Configure loguru logger."""
    settings = get_settings()

    # Remove default handler
    logger.remove()

    # Console handler
    logger.add(
        sys.stderr,
        format=settings.log_format,
        level=settings.log_level,
        colorize=True,
    )

    # File handler
    if settings.log_file:
        log_path = Path(settings.log_file)
        logger.add(
            log_path,
            format=settings.log_format,
            level=settings.log_level,
            rotation="10 MB",
            retention="7 days",
            compression="zip",
        )


def get_logger(name: str):
    """Get logger instance for module."""
    return logger.bind(name=name)
