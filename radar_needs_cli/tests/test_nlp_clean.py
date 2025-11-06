"""Tests for text cleaning."""
import pytest

from radar.nlp.clean import (
    clean_text,
    normalize_whitespace,
    remove_emails,
    remove_emojis,
    remove_urls,
)


class TestTextCleaning:
    """Tests for text cleaning functions."""

    def test_remove_urls(self):
        """Test URL removal."""
        text = "Check out https://example.com for more info"
        cleaned = remove_urls(text)
        assert "https://example.com" not in cleaned
        assert "Check out" in cleaned

    def test_remove_emails(self):
        """Test email removal."""
        text = "Contact me at john@example.com for details"
        cleaned = remove_emails(text)
        assert "john@example.com" not in cleaned
        assert "Contact me at" in cleaned

    def test_remove_emojis(self):
        """Test emoji removal."""
        text = "Great app! 😊👍"
        cleaned = remove_emojis(text)
        assert "😊" not in cleaned
        assert "👍" not in cleaned
        assert "Great app!" in cleaned

    def test_normalize_whitespace(self):
        """Test whitespace normalization."""
        text = "Multiple   spaces    here"
        cleaned = normalize_whitespace(text)
        assert cleaned == "Multiple spaces here"

    def test_clean_text_full(self):
        """Test full text cleaning."""
        text = "Check  https://example.com  contact@email.com   😊"
        cleaned = clean_text(text, lowercase=True)
        assert "https://" not in cleaned
        assert "@email.com" not in cleaned
        assert "😊" not in cleaned
        assert cleaned == "check"

    def test_clean_text_preserve_case(self):
        """Test cleaning with case preservation."""
        text = "Hello World"
        cleaned = clean_text(text, lowercase=False)
        assert cleaned == "Hello World"

    def test_clean_text_empty(self):
        """Test cleaning empty text."""
        assert clean_text(None) == ""
        assert clean_text("") == ""
