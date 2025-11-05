# core/llm.py
"""
LLM client supporting Ollama, Gemini, and OpenAI.
"""
import httpx
from typing import List, Dict, Optional
from core.config import settings
from core.logger import log


class LLMClient:
    """Client to interact with LLM providers (Ollama, Gemini, OpenAI)."""

    def __init__(self):
        self.timeout = httpx.Timeout(120.0, connect=10.0)

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """
        Send chat completion request to configured LLM provider.

        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text response
        """
        max_tokens = max_tokens or settings.max_tokens
        temperature = temperature or settings.temperature

        try:
            if settings.use_gemini and settings.gemini_api_key:
                return await self._gemini_completion(messages, max_tokens, temperature)
            elif settings.use_openai and settings.openai_api_key:
                return await self._openai_completion(messages, max_tokens, temperature)
            else:
                return await self._ollama_completion(messages, max_tokens, temperature)
        except Exception as e:
            log.error(f"LLM completion error: {e}")
            raise

    async def _ollama_completion(
        self, messages: List[Dict[str, str]], max_tokens: int, temperature: float
    ) -> str:
        """Call Ollama API using OpenAI-compatible endpoint."""
        url = f"{settings.ollama_base_url}/v1/chat/completions"

        payload = {
            "model": settings.ollama_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            log.debug(f"Calling Ollama: {url} with {len(messages)} messages")
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            log.debug(f"Ollama response: {content[:100]}...")
            return content.strip()

    async def _gemini_completion(
        self, messages: List[Dict[str, str]], max_tokens: int, temperature: float
    ) -> str:
        """Call Google Gemini API."""
        # Gemini uses different message format
        # This is a simplified implementation
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={settings.gemini_api_key}"

        # Convert messages to Gemini format
        parts = []
        for msg in messages:
            if msg["role"] == "user":
                parts.append({"text": msg["content"]})
            elif msg["role"] == "assistant":
                parts.append({"text": msg["content"]})

        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            log.debug(f"Calling Gemini API")
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

            content = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            log.debug(f"Gemini response: {content[:100]}...")
            return content.strip()

    async def _openai_completion(
        self, messages: List[Dict[str, str]], max_tokens: int, temperature: float
    ) -> str:
        """Call OpenAI API."""
        url = "https://api.openai.com/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "gpt-4",  # or gpt-3.5-turbo
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            log.debug(f"Calling OpenAI API")
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            log.debug(f"OpenAI response: {content[:100]}...")
            return content.strip()


# Global LLM client instance
llm_client = LLMClient()
