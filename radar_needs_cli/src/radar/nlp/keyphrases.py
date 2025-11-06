"""Keyphrase extraction."""
from typing import List, Tuple, Optional

try:
    import yake

    YAKE_AVAILABLE = True
except ImportError:
    YAKE_AVAILABLE = False

from radar.nlp.clean import clean_text
from radar.nlp.langid import detect_language
from radar.utils.log import get_logger

logger = get_logger(__name__)


def extract_keyphrases_yake(
    text: Optional[str],
    lang: Optional[str] = None,
    max_keyphrases: int = 10,
    ngram_size: int = 3,
) -> List[Tuple[str, float]]:
    """
    Extract keyphrases using YAKE algorithm.

    Args:
        text: Input text
        lang: Language code (auto-detected if None)
        max_keyphrases: Maximum number of keyphrases to extract
        ngram_size: Maximum n-gram size

    Returns:
        List of (phrase, score) tuples, sorted by relevance
    """
    if not text or not YAKE_AVAILABLE:
        return []

    # Detect language
    if lang is None:
        lang = detect_language(text)
        if lang is None:
            lang = "en"

    # Map language codes to YAKE supported languages
    lang_map = {"es": "es", "en": "en", "pt": "pt", "fr": "fr", "de": "de", "it": "it"}
    yake_lang = lang_map.get(lang, "en")

    try:
        # Initialize YAKE
        kw_extractor = yake.KeywordExtractor(
            lan=yake_lang,
            n=ngram_size,
            dedupLim=0.7,
            top=max_keyphrases,
            features=None,
        )

        # Extract keywords
        keywords = kw_extractor.extract_keywords(text)

        # YAKE returns (phrase, score) where lower score = more relevant
        # Convert to higher score = more relevant
        keywords = [(phrase, 1.0 - score) for phrase, score in keywords]

        return keywords

    except Exception as e:
        logger.error(f"Error extracting keyphrases with YAKE: {e}")
        return []


def extract_keyphrases_simple(
    text: Optional[str], max_keyphrases: int = 10
) -> List[Tuple[str, float]]:
    """
    Simple keyphrase extraction based on word frequency.

    Args:
        text: Input text
        max_keyphrases: Maximum number of keyphrases

    Returns:
        List of (phrase, score) tuples
    """
    if not text:
        return []

    # Clean text
    cleaned = clean_text(text, lowercase=True)

    # Extract words
    words = cleaned.split()

    # Count frequencies
    freq = {}
    for word in words:
        if len(word) >= 3:  # Skip short words
            freq[word] = freq.get(word, 0) + 1

    # Sort by frequency
    sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)

    # Take top N
    top_words = sorted_words[:max_keyphrases]

    # Normalize scores to 0-1
    max_freq = max(f for _, f in top_words) if top_words else 1
    return [(word, freq / max_freq) for word, freq in top_words]


def extract_keyphrases(
    text: Optional[str],
    lang: Optional[str] = None,
    max_keyphrases: int = 10,
    use_yake: bool = True,
) -> List[dict]:
    """
    Extract keyphrases from text.

    Args:
        text: Input text
        lang: Language code
        max_keyphrases: Maximum number of keyphrases
        use_yake: Use YAKE if available, else simple extraction

    Returns:
        List of {phrase: str, score: float} dicts
    """
    if use_yake and YAKE_AVAILABLE:
        keyphrases = extract_keyphrases_yake(text, lang, max_keyphrases)
    else:
        keyphrases = extract_keyphrases_simple(text, max_keyphrases)

    return [{"phrase": phrase, "score": score} for phrase, score in keyphrases]
