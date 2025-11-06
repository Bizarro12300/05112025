"""Language detection."""
from typing import Optional

try:
    from langdetect import detect, LangDetectException

    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False

from radar.utils.log import get_logger

logger = get_logger(__name__)


def detect_language(text: Optional[str]) -> Optional[str]:
    """
    Detect language of text.

    Args:
        text: Input text

    Returns:
        ISO 639-1 language code (e.g., 'en', 'es') or None
    """
    if not text or not LANGDETECT_AVAILABLE:
        return None

    # Need at least 20 characters for reliable detection
    if len(text.strip()) < 20:
        return None

    try:
        return detect(text)
    except LangDetectException:
        logger.debug(f"Could not detect language for text: {text[:50]}...")
        return None


def is_english(text: Optional[str]) -> bool:
    """Check if text is in English."""
    lang = detect_language(text)
    return lang == "en"


def is_spanish(text: Optional[str]) -> bool:
    """Check if text is in Spanish."""
    lang = detect_language(text)
    return lang == "es"
