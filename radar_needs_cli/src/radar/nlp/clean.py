"""Text cleaning and normalization."""
import re
from typing import Optional

from unidecode import unidecode

# URL pattern
URL_PATTERN = re.compile(
    r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
)

# Email pattern
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

# Emoji pattern (basic)
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map symbols
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "]+",
    flags=re.UNICODE,
)


def remove_urls(text: str) -> str:
    """Remove URLs from text."""
    return URL_PATTERN.sub("", text)


def remove_emails(text: str) -> str:
    """Remove email addresses from text."""
    return EMAIL_PATTERN.sub("", text)


def remove_emojis(text: str) -> str:
    """Remove emojis from text."""
    return EMOJI_PATTERN.sub("", text)


def normalize_whitespace(text: str) -> str:
    """Normalize whitespace (collapse multiple spaces, trim)."""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def remove_special_chars(text: str, keep_punctuation: bool = True) -> str:
    """Remove special characters, optionally keeping punctuation."""
    if keep_punctuation:
        # Keep alphanumeric, spaces, and basic punctuation
        text = re.sub(r"[^a-zA-Z0-9\s.,!?;:\-']", "", text)
    else:
        # Keep only alphanumeric and spaces
        text = re.sub(r"[^a-zA-Z0-9\s]", "", text)
    return text


def clean_text(
    text: Optional[str],
    lowercase: bool = True,
    remove_url: bool = True,
    remove_email: bool = True,
    remove_emoji: bool = True,
    remove_special: bool = False,
    normalize_unicode: bool = True,
) -> str:
    """
    Clean and normalize text.

    Args:
        text: Input text
        lowercase: Convert to lowercase
        remove_url: Remove URLs
        remove_email: Remove email addresses
        remove_emoji: Remove emojis
        remove_special: Remove special characters
        normalize_unicode: Normalize unicode to ASCII

    Returns:
        Cleaned text
    """
    if not text:
        return ""

    # Remove URLs
    if remove_url:
        text = remove_urls(text)

    # Remove emails
    if remove_email:
        text = remove_emails(text)

    # Remove emojis
    if remove_emoji:
        text = remove_emojis(text)

    # Normalize unicode
    if normalize_unicode:
        text = unidecode(text)

    # Remove special characters
    if remove_special:
        text = remove_special_chars(text)

    # Normalize whitespace
    text = normalize_whitespace(text)

    # Lowercase
    if lowercase:
        text = text.lower()

    return text


def extract_keywords_simple(text: str, min_length: int = 3) -> list[str]:
    """
    Extract simple keywords from text (words with min length).

    Args:
        text: Input text
        min_length: Minimum word length

    Returns:
        List of keywords
    """
    words = re.findall(r"\b\w+\b", text.lower())
    return [w for w in words if len(w) >= min_length]
