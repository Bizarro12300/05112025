# connectors/whatsapp_baileys.py
"""
WhatsApp connector using Baileys API.
"""
import httpx
from typing import Optional
from core.config import settings
from core.logger import log


class BaileysClient:
    """Client for Baileys WhatsApp API."""

    def __init__(self):
        self.base_url = settings.baileys_base_url
        self.token = settings.baileys_token
        self.instance_id = settings.baileys_instance_id
        self.timeout = httpx.Timeout(30.0, connect=10.0)

    def _get_headers(self) -> dict:
        """Get request headers with authentication."""
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def send_text(self, to_phone: str, text: str) -> bool:
        """
        Send text message to WhatsApp number.

        Args:
            to_phone: Phone number with country code (e.g., "50688887777")
            text: Message text

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            # Ensure phone has @s.whatsapp.net suffix
            if "@" not in to_phone:
                to_phone = f"{to_phone}@s.whatsapp.net"

            url = f"{self.base_url}/sendText"
            payload = {
                "sessionId": self.instance_id,
                "to": to_phone,
                "text": text,
            }

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                log.info(f"Sending text to {to_phone}: {text[:50]}...")
                response = await client.post(url, json=payload, headers=self._get_headers())
                response.raise_for_status()
                log.info(f"Text sent successfully to {to_phone}")
                return True

        except httpx.HTTPStatusError as e:
            log.error(f"HTTP error sending text: {e.response.status_code} - {e.response.text}")
            return False
        except Exception as e:
            log.error(f"Error sending text: {e}")
            return False

    async def send_audio(
        self,
        to_phone: str,
        file_path: str,
        caption: Optional[str] = None,
        ptt: bool = True,
    ) -> bool:
        """
        Send audio file to WhatsApp number.

        Args:
            to_phone: Phone number with country code
            file_path: Path to audio file (OGG/OPUS recommended)
            caption: Optional caption
            ptt: If True, send as voice note (push-to-talk)

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            # Ensure phone has @s.whatsapp.net suffix
            if "@" not in to_phone:
                to_phone = f"{to_phone}@s.whatsapp.net"

            # Read audio file
            with open(file_path, "rb") as f:
                audio_bytes = f.read()

            # Baileys typically uses /sendFile or /sendAudio endpoint
            # Try /sendFile first (more common)
            url = f"{self.base_url}/sendFile"

            # Some Baileys implementations use multipart/form-data
            files = {
                "file": ("audio.ogg", audio_bytes, "audio/ogg"),
            }

            data = {
                "sessionId": self.instance_id,
                "to": to_phone,
                "filename": "audio.ogg",
            }

            if caption:
                data["caption"] = caption

            if ptt:
                data["ptt"] = "true"

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                log.info(f"Sending audio to {to_phone}")
                # Note: when using files, don't send Content-Type header
                headers = {}
                if self.token:
                    headers["Authorization"] = f"Bearer {self.token}"

                response = await client.post(url, files=files, data=data, headers=headers)
                response.raise_for_status()
                log.info(f"Audio sent successfully to {to_phone}")
                return True

        except httpx.HTTPStatusError as e:
            log.error(f"HTTP error sending audio: {e.response.status_code} - {e.response.text}")
            return False
        except Exception as e:
            log.error(f"Error sending audio: {e}")
            return False

    async def download_media(self, media_url: str) -> Optional[bytes]:
        """
        Download media from URL.

        Args:
            media_url: URL to media file

        Returns:
            Media bytes or None if download fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                log.info(f"Downloading media from {media_url}")
                response = await client.get(media_url)
                response.raise_for_status()
                log.info(f"Media downloaded: {len(response.content)} bytes")
                return response.content

        except httpx.HTTPStatusError as e:
            log.error(f"HTTP error downloading media: {e.response.status_code}")
            return None
        except Exception as e:
            log.error(f"Error downloading media: {e}")
            return None


# Global Baileys client
baileys_client = BaileysClient()
