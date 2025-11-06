"""Complaint detection."""
import json
from pathlib import Path
from typing import Optional

from radar.nlp.langid import detect_language
from radar.utils.log import get_logger

logger = get_logger(__name__)

# Load patterns
_patterns = None


def load_patterns():
    """Load complaint patterns from JSON file."""
    global _patterns
    if _patterns is None:
        pattern_file = Path(__file__).parent.parent.parent / "resources" / "patterns" / "complaint_patterns.json"
        if pattern_file.exists():
            with open(pattern_file, "r", encoding="utf-8") as f:
                _patterns = json.load(f)
        else:
            logger.warning(f"Complaint patterns file not found: {pattern_file}")
            _patterns = {"en": {"strong": [], "medium": [], "weak": []}, "es": {"strong": [], "medium": [], "weak": []}}
    return _patterns


def detect_complaint(text: Optional[str], lang: Optional[str] = None) -> float:
    """
    Detect complaint/frustration in text.

    Args:
        text: Input text
        lang: Language code (auto-detected if None)

    Returns:
        Complaint score from 0 to 1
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


def is_complaint(text: Optional[str], threshold: float = 0.5) -> bool:
    """
    Check if text is a complaint.

    Args:
        text: Input text
        threshold: Minimum score to consider as complaint

    Returns:
        True if text is a complaint above threshold
    """
    return detect_complaint(text) >= threshold
