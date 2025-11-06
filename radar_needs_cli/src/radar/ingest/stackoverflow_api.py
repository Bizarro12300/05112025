"""StackOverflow/StackExchange data provider."""
from datetime import datetime
from typing import AsyncGenerator, List

try:
    from stackapi import StackAPI

    STACKAPI_AVAILABLE = True
except ImportError:
    STACKAPI_AVAILABLE = False

from radar.config import get_settings
from radar.ingest.base import IngestedItem, Provider
from radar.utils.log import get_logger

logger = get_logger(__name__)


class StackOverflowProvider(Provider):
    """StackOverflow provider using StackExchange API."""

    def __init__(self):
        super().__init__("stackoverflow")
        self.stack = None

    async def is_available(self) -> bool:
        """Check if StackAPI is available."""
        return STACKAPI_AVAILABLE

    async def _init_stack(self):
        """Initialize StackAPI."""
        if self.stack is not None:
            return

        settings = get_settings()
        self.stack = StackAPI("stackoverflow", key=settings.stackoverflow_key)

    def _question_to_item(self, question: dict) -> IngestedItem:
        """Convert StackOverflow question to IngestedItem."""
        return IngestedItem(
            source=self.source_name,
            external_id=f"so_{question.get('question_id')}",
            title=question.get("title"),
            text=question.get("body_markdown") or question.get("body"),
            url=question.get("link"),
            author=question.get("owner", {}).get("display_name"),
            created_at=datetime.fromtimestamp(question.get("creation_date"))
            if question.get("creation_date")
            else None,
            score=question.get("score", 0),
            views=question.get("view_count", 0),
            comments_count=question.get("answer_count", 0),
            tags=question.get("tags", []),
        )

    async def fetch(
        self,
        keywords: List[str],
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
        tags: List[str] | None = None,
        **kwargs,
    ) -> AsyncGenerator[IngestedItem, None]:
        """
        Fetch questions from StackOverflow.

        Args:
            keywords: Search keywords
            since: Start date
            until: End date
            limit: Max questions
            tags: Filter by tags (e.g., ['python', 'api'])
        """
        await self._init_stack()

        logger.info(f"Fetching from StackOverflow: keywords={keywords}, limit={limit}")

        for keyword in keywords:
            try:
                # Build search parameters
                params = {
                    "sort": "relevance",
                    "order": "desc",
                    "pagesize": min(limit, 100),
                    "filter": "withbody",
                }

                # Add date filters
                if since:
                    params["fromdate"] = int(since.timestamp())
                if until:
                    params["todate"] = int(until.timestamp())

                # Add tag filter
                if tags:
                    params["tagged"] = ";".join(tags)

                # Search questions
                questions = self.stack.fetch("search/advanced", intitle=keyword, **params)

                for question in questions.get("items", []):
                    yield self._question_to_item(question)

            except Exception as e:
                logger.error(f"Error fetching from StackOverflow for keyword '{keyword}': {e}")
                continue

    async def close(self):
        """Clean up resources."""
        pass
