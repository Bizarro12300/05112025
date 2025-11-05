# core/audio.py
"""
Audio processing: STT (Speech-to-Text) and TTS (Text-to-Speech).
"""
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
from faster_whisper import WhisperModel
from core.config import settings
from core.logger import log


class AudioProcessor:
    """Handle audio transcription (STT) and synthesis (TTS)."""

    def __init__(self):
        """Initialize Whisper model for STT."""
        self.whisper_model: Optional[WhisperModel] = None
        self._init_whisper()

    def _init_whisper(self):
        """Initialize Whisper model."""
        try:
            log.info(f"Loading Whisper model: {settings.stt_model_size}")
            self.whisper_model = WhisperModel(
                settings.stt_model_size,
                device=settings.stt_device,
                compute_type=settings.stt_compute_type,
            )
            log.info("Whisper model loaded successfully")
        except Exception as e:
            log.error(f"Failed to load Whisper model: {e}")
            self.whisper_model = None

    def ensure_wav(self, audio_bytes: bytes) -> str:
        """
        Convert audio bytes to WAV format (16kHz, mono).

        Args:
            audio_bytes: Audio file bytes (any format)

        Returns:
            Path to WAV file

        Raises:
            RuntimeError: If conversion fails
        """
        with tempfile.NamedTemporaryFile(delete=False, suffix=".input") as input_file:
            input_file.write(audio_bytes)
            input_path = input_file.name

        output_path = tempfile.mktemp(suffix=".wav")

        try:
            # Use ffmpeg to convert to WAV 16kHz mono
            cmd = [
                "ffmpeg",
                "-i", input_path,
                "-ar", "16000",
                "-ac", "1",
                "-y",
                output_path,
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                raise RuntimeError(f"ffmpeg conversion failed: {result.stderr}")

            log.debug(f"Converted audio to WAV: {output_path}")
            return output_path

        except subprocess.TimeoutExpired:
            raise RuntimeError("Audio conversion timeout")
        except Exception as e:
            raise RuntimeError(f"Audio conversion error: {e}")
        finally:
            # Clean up input file
            try:
                os.unlink(input_path)
            except Exception:
                pass

    def stt_transcribe(self, audio_bytes: bytes) -> str:
        """
        Transcribe audio to text using Whisper.

        Args:
            audio_bytes: Audio file bytes

        Returns:
            Transcribed text

        Raises:
            RuntimeError: If transcription fails
        """
        if not self.whisper_model:
            raise RuntimeError("Whisper model not initialized")

        wav_path = None
        try:
            # Convert to WAV
            wav_path = self.ensure_wav(audio_bytes)

            # Transcribe
            log.info(f"Transcribing audio from {wav_path}")
            segments, info = self.whisper_model.transcribe(
                wav_path,
                language=settings.stt_language,
                beam_size=5,
            )

            # Collect all segments
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text)

            transcription = " ".join(text_parts).strip()
            log.info(f"Transcription: {transcription}")

            return transcription

        except Exception as e:
            log.error(f"Transcription error: {e}")
            raise RuntimeError(f"Failed to transcribe audio: {e}")
        finally:
            # Clean up WAV file
            if wav_path and os.path.exists(wav_path):
                try:
                    os.unlink(wav_path)
                except Exception:
                    pass

    def tts_to_ogg(self, text: str) -> str:
        """
        Convert text to audio file (OGG/OPUS format).

        Uses piper for TTS, then converts to OGG with ffmpeg.

        Args:
            text: Text to speak

        Returns:
            Path to OGG audio file

        Raises:
            RuntimeError: If TTS fails
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        wav_path = tempfile.mktemp(suffix=".wav")
        ogg_path = tempfile.mktemp(suffix=".ogg")

        try:
            # Generate audio with piper
            log.info(f"Generating TTS for text: {text[:50]}...")

            # Piper command: echo "text" | piper --model path --output_file output.wav
            piper_cmd = [
                "piper",
                "--model", settings.piper_model_path,
                "--output_file", wav_path,
            ]

            result = subprocess.run(
                piper_cmd,
                input=text,
                text=True,
                capture_output=True,
                timeout=30,
            )

            if result.returncode != 0:
                raise RuntimeError(f"Piper TTS failed: {result.stderr}")

            if not os.path.exists(wav_path):
                raise RuntimeError("Piper did not generate WAV file")

            # Convert WAV to OGG/OPUS with ffmpeg
            ffmpeg_cmd = [
                "ffmpeg",
                "-i", wav_path,
                "-c:a", "libopus",
                "-b:a", settings.audio_bitrate,
                "-y",
                ogg_path,
            ]

            result = subprocess.run(
                ffmpeg_cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                raise RuntimeError(f"ffmpeg OGG conversion failed: {result.stderr}")

            if not os.path.exists(ogg_path):
                raise RuntimeError("ffmpeg did not generate OGG file")

            log.info(f"Generated TTS audio: {ogg_path}")
            return ogg_path

        except subprocess.TimeoutExpired:
            raise RuntimeError("TTS generation timeout")
        except Exception as e:
            log.error(f"TTS error: {e}")
            raise RuntimeError(f"Failed to generate TTS: {e}")
        finally:
            # Clean up WAV file
            if os.path.exists(wav_path):
                try:
                    os.unlink(wav_path)
                except Exception:
                    pass


# Global audio processor instance
audio_processor = AudioProcessor()
