"""Need intent detection."""
import json
from pathlib import Path
from typing import Optional

from radar.nlp.langid import detect_language
from radar.utils.log import get_logger

logger = get_logger(__name__)

# Load patterns
_patterns = None


def load_patterns():
    """Load need patterns from JSON file."""
    global _patterns
    if _patterns is None:
        pattern_file = Path(__file__).parent.parent.parent / "resources" / "patterns" / "need_patterns.json"
        if pattern_file.exists():
            with open(pattern_file, "r", encoding="utf-8") as f:
                _patterns = json.load(f)
        else:
            logger.warning(f"Need patterns file not found: {pattern_file}")
            _patterns = {"en": {"strong": [], "medium": [], "weak": []}, "es": {"strong": [], "medium": [], "weak": []}}
    return _patterns


def detect_need_intent(text: Optional[str], lang: Optional[str] = None) -> float:
    """
    Detect need/want intent in text.

    Args:
        text: Input text
        lang: Language code (auto-detected if None)

    Returns:
        Need intent score from 0 to 1
    """
    if not text:
        return 0.0

    text_lower = text.lower()

    # Detect language if not provided
    if lang is None:
        lang = detect_language(text)

    # Default to English if unknown
    if lang not in ["en", "es"]:
        lang = "en"

    patterns = load_patterns()
    lang_patterns = patterns.get(lang, patterns["en"])

    # Count pattern matches with weights
    strong_count = sum(1 for pattern in lang_patterns["strong"] if pattern in text_lower)
    medium_count = sum(1 for pattern in lang_patterns["medium"] if pattern in text_lower)
    weak_count = sum(1 for pattern in lang_patterns["weak"] if pattern in text_lower)

    # Calculate weighted score
    score = (strong_count * 1.0) + (medium_count * 0.6) + (weak_count * 0.3)

    # Normalize to 0-1 range (cap at 1.0)
    score = min(score, 1.0)

    return score


def has_need_intent(text: Optional[str], threshold: float = 0.6) -> bool:
    """
    Check if text expresses a need/want.

    Args:
        text: Input text
        threshold: Minimum score to consider as need

    Returns:
        True if text expresses need above threshold
    """
    return detect_need_intent(text) >= threshold
