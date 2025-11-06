"""Base provider interface for data ingestion."""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import AsyncGenerator, Dict, Any, List
from dataclasses import dataclass


@dataclass
class IngestedItem:
    """Standard format for ingested items across all sources."""

    source: str
    external_id: str | None
    title: str | None
    text: str | None
    url: str | None
    author: str | None
    created_at: datetime | None
    lang: str | None = None

    # Metrics (source-dependent)
    upvotes: int | None = None
    score: int | None = None
    comments_count: int | None = None
    views: int | None = None
    likes: int | None = None
    stars: int | None = None
    forks: int | None = None
    replies: int | None = None
    rating: float | None = None

    # App-specific
    app_id: str | None = None
    tags: List[str] | None = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database insertion."""
        return {
            "source": self.source,
            "external_id": self.external_id,
            "title": self.title,
            "text": self.text,
            "url": self.url,
            "author": self.author,
            "created_at": self.created_at,
            "lang": self.lang,
            "upvotes": self.upvotes,
            "score": self.score,
            "comments_count": self.comments_count,
            "views": self.views,
            "likes": self.likes,
            "stars": self.stars,
            "forks": self.forks,
            "replies": self.replies,
            "rating": self.rating,
            "app_id": self.app_id,
            "tags": self.tags,
        }


class Provider(ABC):
    """Abstract base class for data providers."""

    def __init__(self, source_name: str):
        """
        Initialize provider.

        Args:
            source_name: Name of the source (e.g., 'reddit', 'twitter')
        """
        self.source_name = source_name

    @abstractmethod
    async def fetch(
        self,
        keywords: List[str],
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
        **kwargs,
    ) -> AsyncGenerator[IngestedItem, None]:
        """
        Fetch items from source.

        Args:
            keywords: List of keywords to search
            since: Start date filter
            until: End date filter
            limit: Maximum items to fetch
            **kwargs: Provider-specific parameters

        Yields:
            IngestedItem objects
        """
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        """
        Check if provider is available (has credentials, etc.).

        Returns:
            True if provider can be used
        """
        pass

    async def close(self):
        """Clean up resources."""
        pass
