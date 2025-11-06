"""GitHub Issues data provider."""
from datetime import datetime
from typing import AsyncGenerator, List

try:
    from github import Github, Auth

    PYGITHUB_AVAILABLE = True
except ImportError:
    PYGITHUB_AVAILABLE = False

from radar.config import get_settings
from radar.ingest.base import IngestedItem, Provider
from radar.utils.log import get_logger

logger = get_logger(__name__)


class GitHubIssuesProvider(Provider):
    """GitHub Issues provider using PyGithub."""

    def __init__(self):
        super().__init__("github")
        self.github = None

    async def is_available(self) -> bool:
        """Check if PyGithub is available."""
        return PYGITHUB_AVAILABLE

    async def _init_github(self):
        """Initialize GitHub client."""
        if self.github is not None:
            return

        settings = get_settings()
        if settings.github_token:
            auth = Auth.Token(settings.github_token)
            self.github = Github(auth=auth)
        else:
            # Unauthenticated (60 requests/hour limit)
            self.github = Github()

    def _issue_to_item(self, issue) -> IngestedItem:
        """Convert GitHub issue to IngestedItem."""
        return IngestedItem(
            source=self.source_name,
            external_id=f"gh_{issue.repository.full_name}_{issue.number}",
            title=issue.title,
            text=issue.body,
            url=issue.html_url,
            author=issue.user.login if issue.user else None,
            created_at=issue.created_at,
            comments_count=issue.comments,
            upvotes=issue.reactions.get("+1", 0),
            tags=[label.name for label in issue.labels],
        )

    async def fetch(
        self,
        keywords: List[str],
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
        language: str | None = None,
        **kwargs,
    ) -> AsyncGenerator[IngestedItem, None]:
        """
        Fetch issues from GitHub.

        Args:
            keywords: Search keywords
            since: Start date
            until: End date
            limit: Max issues
            language: Filter by repository language (e.g., 'python')
        """
        await self._init_github()

        logger.info(f"Fetching from GitHub: keywords={keywords}, limit={limit}")

        for keyword in keywords:
            try:
                # Build search query
                query_parts = [keyword, "is:issue"]

                if since:
                    query_parts.append(f"created:>={since.strftime('%Y-%m-%d')}")
                if until:
                    query_parts.append(f"created:<={until.strftime('%Y-%m-%d')}")
                if language:
                    query_parts.append(f"language:{language}")

                query = " ".join(query_parts)

                # Search issues
                issues = self.github.search_issues(query, sort="created", order="desc")

                count = 0
                for issue in issues:
                    if count >= limit:
                        break

                    # Skip pull requests
                    if issue.pull_request:
                        continue

                    yield self._issue_to_item(issue)
                    count += 1

            except Exception as e:
                logger.error(f"Error fetching from GitHub for keyword '{keyword}': {e}")
                continue

    async def close(self):
        """Clean up resources."""
        if self.github:
            self.github.close()
