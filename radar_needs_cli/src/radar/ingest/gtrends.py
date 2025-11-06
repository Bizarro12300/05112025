"""Google Trends data provider."""
from datetime import datetime, timedelta
from typing import AsyncGenerator, List

try:
    from pytrends.request import TrendReq

    PYTRENDS_AVAILABLE = True
except ImportError:
    PYTRENDS_AVAILABLE = False

from radar.config import get_settings
from radar.ingest.base import IngestedItem, Provider
from radar.utils.log import get_logger

logger = get_logger(__name__)


class GoogleTrendsProvider(Provider):
    """Google Trends provider."""

    def __init__(self):
        super().__init__("gtrends")
        self.pytrends = None

    async def is_available(self) -> bool:
        """Check if Google Trends is available."""
        if not PYTRENDS_AVAILABLE:
            logger.warning("pytrends not installed")
            return False

        settings = get_settings()
        return settings.gtrends_enabled

    async def _init_pytrends(self):
        """Initialize pytrends."""
        if self.pytrends is not None:
            return

        settings = get_settings()
        self.pytrends = TrendReq(
            hl=settings.gtrends_language, tz=settings.gtrends_timezone, timeout=(10, 25)
        )

    async def fetch(
        self,
        keywords: List[str],
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
        category: int = 0,  # 0 = all categories
        geo: str = "",  # '' = worldwide
        **kwargs,
    ) -> AsyncGenerator[IngestedItem, None]:
        """
        Fetch trending data from Google Trends.

        Args:
            keywords: Keywords to track
            since: Start date
            until: End date
            limit: Not used (Trends returns time series)
            category: Category ID (0 = all)
            geo: Geographic region (e.g., 'US', 'ES')
        """
        await self._init_pytrends()

        # Determine timeframe
        if since and until:
            timeframe = f"{since.strftime('%Y-%m-%d')} {until.strftime('%Y-%m-%d')}"
        elif since:
            timeframe = f"{since.strftime('%Y-%m-%d')} {datetime.now().strftime('%Y-%m-%d')}"
        else:
            timeframe = "today 3-m"  # Last 3 months

        logger.info(f"Fetching from Google Trends: keywords={keywords}, timeframe={timeframe}")

        # Process keywords in batches of 5 (Google Trends limit)
        for i in range(0, len(keywords), 5):
            batch = keywords[i : i + 5]

            try:
                # Build payload
                self.pytrends.build_payload(
                    batch, cat=category, timeframe=timeframe, geo=geo, gprop=""
                )

                # Get interest over time
                interest_df = self.pytrends.interest_over_time()

                if interest_df.empty:
                    logger.warning(f"No data for keywords: {batch}")
                    continue

                # Convert to items (one item per keyword with aggregated stats)
                for keyword in batch:
                    if keyword not in interest_df.columns:
                        continue

                    series = interest_df[keyword]
                    avg_interest = series.mean()
                    max_interest = series.max()
                    trend = series.iloc[-1] - series.iloc[0] if len(series) > 1 else 0

                    # Create summary item
                    yield IngestedItem(
                        source=self.source_name,
                        external_id=f"gtrends_{keyword}_{timeframe}",
                        title=f"Google Trends: {keyword}",
                        text=f"Avg interest: {avg_interest:.1f}, Max: {max_interest}, Trend: {trend:+.1f}",
                        url=f"https://trends.google.com/trends/explore?q={keyword}&geo={geo}",
                        author="Google Trends",
                        created_at=datetime.now(),
                        score=int(avg_interest),
                        views=int(max_interest),
                        tags=[keyword],
                    )

            except Exception as e:
                logger.error(f"Error fetching Google Trends for {batch}: {e}")
                continue

    async def close(self):
        """Clean up resources."""
        pass
