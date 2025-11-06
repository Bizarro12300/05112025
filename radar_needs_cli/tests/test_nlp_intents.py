"""Tests for NLP intent detection."""
import pytest

from radar.nlp.intent_need import detect_need_intent, has_need_intent
from radar.nlp.complaint import detect_complaint, is_complaint


class TestNeedIntent:
    """Tests for need intent detection."""

    def test_strong_need_english(self):
        """Test strong need patterns in English."""
        text = "I really need an app that can track my habits automatically"
        score = detect_need_intent(text, lang="en")
        assert score > 0.8

    def test_strong_need_spanish(self):
        """Test strong need patterns in Spanish."""
        text = "Necesito urgente una aplicación para dividir gastos con amigos"
        score = detect_need_intent(text, lang="es")
        assert score > 0.8

    def test_medium_need_english(self):
        """Test medium need patterns."""
        text = "Looking for something to help with productivity"
        score = detect_need_intent(text, lang="en")
        assert 0.3 < score < 0.8

    def test_weak_need_english(self):
        """Test weak need patterns."""
        text = "What's the best app for note-taking?"
        score = detect_need_intent(text, lang="en")
        assert 0.1 < score < 0.5

    def test_no_need(self):
        """Test text with no need."""
        text = "I love using this app every day"
        score = detect_need_intent(text, lang="en")
        assert score < 0.3

    def test_has_need_intent(self):
        """Test has_need_intent helper."""
        text = "I wish there was an app for managing my side projects"
        assert has_need_intent(text, threshold=0.6)


class TestComplaint:
    """Tests for complaint detection."""

    def test_strong_complaint_english(self):
        """Test strong complaint patterns."""
        text = "This app is terrible and doesn't work at all"
        score = detect_complaint(text, lang="en")
        assert score > 0.8

    def test_strong_complaint_spanish(self):
        """Test strong complaint in Spanish."""
        text = "Esta app es pésima, no funciona nada"
        score = detect_complaint(text, lang="es")
        assert score > 0.8

    def test_medium_complaint_english(self):
        """Test medium complaint patterns."""
        text = "The app has bugs and crashes frequently"
        score = detect_complaint(text, lang="en")
        assert 0.3 < score < 0.8

    def test_weak_complaint_english(self):
        """Test weak complaint patterns."""
        text = "Could be better, needs some improvements"
        score = detect_complaint(text, lang="en")
        assert 0.1 < score < 0.5

    def test_no_complaint(self):
        """Test text with no complaint."""
        text = "Great app, works perfectly"
        score = detect_complaint(text, lang="en")
        assert score < 0.3

    def test_is_complaint(self):
        """Test is_complaint helper."""
        text = "Frustrated with all the missing features"
        assert is_complaint(text, threshold=0.5)
