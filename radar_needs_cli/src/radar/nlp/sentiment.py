"""Sentiment analysis."""
from typing import Optional

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

    VADER_AVAILABLE = True
except ImportError:
    VADER_AVAILABLE = False

from radar.nlp.langid import detect_language
from radar.utils.log import get_logger

logger = get_logger(__name__)

# Initialize VADER
_vader = None


def get_vader():
    """Get or create VADER analyzer."""
    global _vader
    if _vader is None and VADER_AVAILABLE:
        _vader = SentimentIntensityAnalyzer()
    return _vader


def analyze_sentiment(text: Optional[str], lang: Optional[str] = None) -> float:
    """
    Analyze sentiment of text.

    Args:
        text: Input text
        lang: Language code (auto-detected if None)

    Returns:
        Sentiment score from -1 (negative) to 1 (positive)
    """
    if not text:
        return 0.0

    # Detect language if not provided
    if lang is None:
        lang = detect_language(text)

    # Use VADER for English
    if lang == "en":
        vader = get_vader()
        if vader:
            scores = vader.polarity_scores(text)
            return scores["compound"]  # Range: -1 to 1

    # For other languages, use simple rule-based approach
    return _simple_sentiment(text, lang)


def _simple_sentiment(text: str, lang: Optional[str]) -> float:
    """
    Simple rule-based sentiment analysis.

    Args:
        text: Input text
        lang: Language code

    Returns:
        Sentiment score from -1 to 1
    """
    text_lower = text.lower()

    # Positive words
    positive_en = ["good", "great", "awesome", "excellent", "love", "amazing", "best", "perfect"]
    positive_es = [
        "bueno",
        "genial",
        "excelente",
        "increíble",
        "amor",
        "mejor",
        "perfecto",
        "maravilloso",
    ]

    # Negative words
    negative_en = [
        "bad",
        "terrible",
        "awful",
        "hate",
        "worst",
        "poor",
        "horrible",
        "disappointing",
    ]
    negative_es = [
        "malo",
        "terrible",
        "horrible",
        "odio",
        "peor",
        "pobre",
        "decepcionante",
        "pésimo",
    ]

    # Count positive and negative words
    if lang == "es":
        pos_count = sum(1 for word in positive_es if word in text_lower)
        neg_count = sum(1 for word in negative_es if word in text_lower)
    else:
        pos_count = sum(1 for word in positive_en if word in text_lower)
        neg_count = sum(1 for word in negative_en if word in text_lower)

    # Calculate sentiment
    total = pos_count + neg_count
    if total == 0:
        return 0.0

    return (pos_count - neg_count) / total
