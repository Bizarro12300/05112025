"""Product Hunt data provider using GraphQL API."""
from datetime import datetime, timedelta
from typing import AsyncGenerator, List

from radar.config import get_settings
from radar.ingest.base import IngestedItem, Provider
from radar.utils.http import RateLimitedClient
from radar.utils.log import get_logger

logger = get_logger(__name__)


class ProductHuntProvider(Provider):
    """Product Hunt provider using GraphQL API."""

    def __init__(self):
        super().__init__("producthunt")
        self.client = None
        self.api_url = None
        self.token = None

    async def is_available(self) -> bool:
        """Check if Product Hunt API credentials are available."""
        settings = get_settings()
        return settings.has_ph_credentials()

    async def _init_client(self):
        """Initialize HTTP client."""
        if self.client is not None:
            return

        settings = get_settings()
        self.api_url = settings.ph_api_url
        self.token = settings.ph_token
        self.client = RateLimitedClient(rate_limit=1.0)  # PH rate limit: 1 req/sec

    def _post_to_item(self, post: dict) -> IngestedItem:
        """Convert Product Hunt post to IngestedItem."""
        return IngestedItem(
            source=self.source_name,
            external_id=f"ph_{post.get('id')}",
            title=post.get("name"),
            text=post.get("tagline"),
            url=post.get("url"),
            author=post.get("user", {}).get("name") if post.get("user") else None,
            created_at=datetime.fromisoformat(post.get("createdAt").replace("Z", "+00:00"))
            if post.get("createdAt")
            else None,
            upvotes=post.get("votesCount", 0),
            comments_count=post.get("commentsCount", 0),
            tags=post.get("topics", {}).get("edges", [])
            if isinstance(post.get("topics"), dict)
            else [],
        )

    async def fetch(
        self,
        keywords: List[str],
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
        topics: List[str] | None = None,
        **kwargs,
    ) -> AsyncGenerator[IngestedItem, None]:
        """
        Fetch posts from Product Hunt.

        Args:
            keywords: Search keywords
            since: Start date
            until: End date
            limit: Max posts
            topics: Filter by topics (e.g., ['AI', 'Productivity'])
        """
        await self._init_client()

        # GraphQL query for searching posts
        query = """
        query SearchPosts($query: String!, $first: Int!) {
          posts(query: $query, first: $first, order: VOTES) {
            edges {
              node {
                id
                name
                tagline
                description
                url
                createdAt
                votesCount
                commentsCount
                user {
                  name
                }
                topics {
                  edges {
                    node {
                      name
                    }
                  }
                }
              }
            }
          }
        }
        """

        logger.info(f"Fetching from Product Hunt: keywords={keywords}, limit={limit}")

        for keyword in keywords:
            try:
                variables = {"query": keyword, "first": min(limit, 100)}

                response = await self.client.post_json(
                    self.api_url,
                    json={"query": query, "variables": variables},
                    headers={
                        "Authorization": f"Bearer {self.token}",
                        "Content-Type": "application/json",
                    },
                )

                posts = response.get("data", {}).get("posts", {}).get("edges", [])

                for edge in posts:
                    post = edge.get("node", {})

                    # Filter by date
                    if post.get("createdAt"):
                        post_date = datetime.fromisoformat(
                            post.get("createdAt").replace("Z", "+00:00")
                        )
                        if since and post_date < since:
                            continue
                        if until and post_date > until:
                            continue

                    # Filter by topics
                    if topics:
                        post_topics = [
                            t.get("node", {}).get("name")
                            for t in post.get("topics", {}).get("edges", [])
                        ]
                        if not any(topic in post_topics for topic in topics):
                            continue

                    yield self._post_to_item(post)

            except Exception as e:
                logger.error(f"Error fetching from Product Hunt for keyword '{keyword}': {e}")
                continue

    async def close(self):
        """Clean up resources."""
        if self.client:
            await self.client.close()
