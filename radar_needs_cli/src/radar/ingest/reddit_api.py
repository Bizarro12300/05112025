"""Reddit data provider using official API (praw)."""
from datetime import datetime
from typing import AsyncGenerator, List

try:
    import praw
    from praw.models import Submission

    PRAW_AVAILABLE = True
except ImportError:
    PRAW_AVAILABLE = False

from radar.config import get_settings
from radar.ingest.base import IngestedItem, Provider
from radar.utils.log import get_logger

logger = get_logger(__name__)


class RedditAPIProvider(Provider):
    """Reddit provider using official API."""

    def __init__(self):
        super().__init__("reddit")
        self.reddit = None

    async def is_available(self) -> bool:
        """Check if Reddit API credentials are available."""
        if not PRAW_AVAILABLE:
            logger.warning("praw not installed, Reddit API unavailable")
            return False

        settings = get_settings()
        return settings.has_reddit_credentials()

    async def _init_reddit(self):
        """Initialize Reddit client."""
        if self.reddit is not None:
            return

        settings = get_settings()
        self.reddit = praw.Reddit(
            client_id=settings.reddit_client_id,
            client_secret=settings.reddit_client_secret,
            username=settings.reddit_username,
            password=settings.reddit_password,
            user_agent=settings.reddit_user_agent,
        )

    def _submission_to_item(self, submission: "Submission") -> IngestedItem:
        """Convert Reddit submission to IngestedItem."""
        return IngestedItem(
            source=self.source_name,
            external_id=f"reddit_{submission.id}",
            title=submission.title,
            text=submission.selftext if submission.is_self else None,
            url=submission.url,
            author=str(submission.author) if submission.author else None,
            created_at=datetime.fromtimestamp(submission.created_utc),
            upvotes=submission.score,
            comments_count=submission.num_comments,
            tags=[submission.subreddit.display_name] if submission.subreddit else [],
        )

    async def fetch(
        self,
        keywords: List[str],
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
        subreddits: List[str] | None = None,
        **kwargs,
    ) -> AsyncGenerator[IngestedItem, None]:
        """
        Fetch posts from Reddit.

        Args:
            keywords: Search keywords
            since: Start date (not fully supported by Reddit API)
            until: End date (not fully supported by Reddit API)
            limit: Max posts per keyword
            subreddits: List of subreddits to search (default: all)
        """
        await self._init_reddit()

        # Default subreddits for app ideas
        if subreddits is None:
            subreddits = [
                "AppIdeas",
                "Entrepreneur",
                "StartupIdeas",
                "SomebodyMakeThis",
                "Productivity",
                "SideProject",
                "AItools",
            ]

        logger.info(
            f"Fetching from Reddit: keywords={keywords}, subreddits={subreddits}, limit={limit}"
        )

        for keyword in keywords:
            # Search in specified subreddits
            query = " OR ".join(subreddits)
            subreddit = self.reddit.subreddit("+".join(subreddits))

            try:
                # Search posts
                for submission in subreddit.search(
                    keyword, limit=limit, sort="relevance", time_filter="month"
                ):
                    # Filter by date if specified
                    post_date = datetime.fromtimestamp(submission.created_utc)
                    if since and post_date < since:
                        continue
                    if until and post_date > until:
                        continue

                    yield self._submission_to_item(submission)

            except Exception as e:
                logger.error(f"Error fetching from Reddit for keyword '{keyword}': {e}")
                continue

    async def close(self):
        """Clean up resources."""
        # praw doesn't require explicit cleanup
        pass
