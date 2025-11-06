"""HTTP client with rate limiting and retries."""
import asyncio
from typing import Any, Dict, Optional

import httpx
from aiolimiter import AsyncLimiter
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from radar.config import get_settings
from radar.utils.log import get_logger

logger = get_logger(__name__)


class RateLimitedClient:
    """HTTP client with rate limiting and retries."""

    def __init__(
        self,
        rate_limit: float | None = None,
        max_retries: int | None = None,
        timeout: float = 30.0,
    ):
        """
        Initialize rate-limited HTTP client.

        Args:
            rate_limit: Requests per second (default from config)
            max_retries: Max retry attempts (default from config)
            timeout: Request timeout in seconds
        """
        settings = get_settings()
        self.rate_limit = rate_limit or settings.default_rate_limit
        self.max_retries = max_retries or settings.max_retries
        self.timeout = timeout

        # Rate limiter (requests per second)
        self.limiter = AsyncLimiter(max_rate=self.rate_limit, time_period=1.0)

        # HTTP client
        self.client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; RadarNeedsCLI/0.1; +https://github.com/radar-needs-cli)"
            },
        )

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True,
    )
    async def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> httpx.Response:
        """
        GET request with rate limiting and retries.

        Args:
            url: URL to request
            params: Query parameters
            headers: Request headers
            **kwargs: Additional httpx parameters

        Returns:
            Response object
        """
        async with self.limiter:
            logger.debug(f"GET {url}")
            response = await self.client.get(url, params=params, headers=headers, **kwargs)
            response.raise_for_status()
            return response

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True,
    )
    async def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> httpx.Response:
        """
        POST request with rate limiting and retries.

        Args:
            url: URL to request
            data: Form data
            json: JSON data
            headers: Request headers
            **kwargs: Additional httpx parameters

        Returns:
            Response object
        """
        async with self.limiter:
            logger.debug(f"POST {url}")
            response = await self.client.post(
                url, data=data, json=json, headers=headers, **kwargs
            )
            response.raise_for_status()
            return response

    async def get_json(self, url: str, **kwargs) -> Dict[str, Any]:
        """GET request returning JSON."""
        response = await self.get(url, **kwargs)
        return response.json()

    async def post_json(self, url: str, **kwargs) -> Dict[str, Any]:
        """POST request returning JSON."""
        response = await self.post(url, **kwargs)
        return response.json()


# Global client pool
_clients: Dict[str, RateLimitedClient] = {}


def get_client(name: str = "default", rate_limit: float | None = None) -> RateLimitedClient:
    """
    Get or create a named HTTP client.

    Args:
        name: Client name (for connection pooling)
        rate_limit: Custom rate limit

    Returns:
        RateLimitedClient instance
    """
    if name not in _clients:
        _clients[name] = RateLimitedClient(rate_limit=rate_limit)
    return _clients[name]


async def close_all_clients():
    """Close all HTTP clients."""
    for client in _clients.values():
        await client.close()
    _clients.clear()
