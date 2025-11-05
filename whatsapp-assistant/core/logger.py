# core/logger.py
"""
Logging configuration using loguru.
"""
import sys
from loguru import logger
from core.config import settings


def setup_logger():
    """Configure loguru logger with custom format and level."""
    # Remove default handler
    logger.remove()

    # Add custom handler with format
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.log_level,
        colorize=True,
    )

    return logger


# Initialize logger on module import
log = setup_logger()
