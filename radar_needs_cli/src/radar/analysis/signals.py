"""Signal processing and scoring."""
from datetime import datetime, timedelta
from typing import List, Optional

import numpy as np
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from radar.config import get_settings
from radar.models import Item, Signal, Topic
from radar.nlp.clean import clean_text
from radar.nlp.complaint import detect_complaint
from radar.nlp.intent_need import detect_need_intent
from radar.nlp.keyphrases import extract_keyphrases
from radar.nlp.langid import detect_language
from radar.nlp.sentiment import analyze_sentiment
from radar.utils.log import get_logger

logger = get_logger(__name__)


async def process_item_signals(session: AsyncSession, item: Item) -> Signal:
    """
    Process NLP signals for an item.

    Args:
        session: Database session
        item: Item to process

    Returns:
        Signal object
    """
    # Combine title and text
    full_text = f"{item.title or ''} {item.text or ''}".strip()

    # Detect language
    lang = detect_language(full_text)

    # Update item language
    item.lang = lang

    # Analyze sentiment
    sentiment = analyze_sentiment(full_text, lang)

    # Detect need intent
    need_intent = detect_need_intent(full_text, lang)

    # Detect complaint
    complaint = detect_complaint(full_text, lang)

    # Extract keyphrases
    keyphrases = extract_keyphrases(full_text, lang, max_keyphrases=10)

    # Create signal
    signal = Signal(
        item_id=item.id,
        sentiment=sentiment,
        need_intent=need_intent,
        complaint=complaint,
        keyphrases=keyphrases,
        entities=[],  # TODO: NER with spaCy
    )

    session.add(signal)
    return signal


def normalize_scores(values: List[float], percentile_range: tuple = (10, 90)) -> np.ndarray:
    """
    Normalize scores to 0-1 range using percentiles.

    Args:
        values: List of values
        percentile_range: (p_min, p_max) percentiles

    Returns:
        Normalized array
    """
    if not values:
        return np.array([])

    arr = np.array(values)

    p_min, p_max = percentile_range
    v_min = np.percentile(arr, p_min)
    v_max = np.percentile(arr, p_max)

    if v_max == v_min:
        return np.ones_like(arr) * 0.5

    normalized = (arr - v_min) / (v_max - v_min)
    return np.clip(normalized, 0.0, 1.0)


async def calculate_engagement_score(item: Item) -> float:
    """
    Calculate normalized engagement score for an item.

    Args:
        item: Item object

    Returns:
        Engagement score (0-1)
    """
    source = item.source.lower()

    if source == "reddit":
        raw_score = (item.upvotes or 0) + 0.5 * (item.comments_count or 0)
    elif source in ["twitter", "x"]:
        raw_score = (item.likes or 0) + (item.replies or 0)
    elif source == "producthunt":
        raw_score = (item.upvotes or 0) + (item.comments_count or 0)
    elif source == "stackoverflow":
        raw_score = (item.score or 0) + (item.comments_count or 0)
    elif source == "github":
        raw_score = (item.stars or 0) + (item.comments_count or 0)
    elif source in ["playstore", "appstore"]:
        # Higher dissatisfaction = higher score (opportunity)
        if item.rating:
            raw_score = (5.0 - item.rating) * (item.views or 1)
        else:
            raw_score = 0
    else:
        raw_score = item.score or item.upvotes or 0

    # Simple normalization (will be normalized across all items later)
    return float(raw_score)


class OpportunityScorer:
    """Calculate opportunity scores for topics/keywords."""

    def __init__(
        self,
        window_days: int = 14,
        growth_window_weeks: int = 4,
        weights: Optional[dict] = None,
    ):
        """
        Initialize scorer.

        Args:
            window_days: Analysis window in days
            growth_window_weeks: Growth comparison window in weeks
            weights: Score component weights
        """
        self.window_days = window_days
        self.growth_window_weeks = growth_window_weeks

        # Default weights
        self.weights = weights or {
            "volume": 0.40,
            "growth": 0.30,
            "engagement": 0.20,
            "complaint": 0.10,
        }

    async def score_topic(
        self,
        session: AsyncSession,
        topic_id: Optional[int] = None,
        keyword: Optional[str] = None,
    ) -> dict:
        """
        Calculate opportunity score for a topic or keyword.

        Args:
            session: Database session
            topic_id: Topic ID (if scoring by topic)
            keyword: Keyword (if scoring by keyword)

        Returns:
            Score dict with components
        """
        settings = get_settings()
        now = datetime.utcnow()
        window_start = now - timedelta(days=self.window_days)

        # Build query
        query = (
            select(Item, Signal)
            .join(Signal, Item.id == Signal.item_id)
            .where(
                and_(
                    Item.created_at >= window_start,
                    Signal.need_intent >= settings.need_intent_threshold,
                )
            )
        )

        if topic_id is not None:
            query = query.where(Signal.topic_id == topic_id)

        if keyword is not None:
            # Search in title, text, or tags
            query = query.where(
                (Item.title.ilike(f"%{keyword}%"))
                | (Item.text.ilike(f"%{keyword}%"))
                | (func.json_contains(Item.tags, keyword))
            )

        result = await session.execute(query)
        items_signals = result.all()

        if not items_signals:
            return {
                "topic_id": topic_id,
                "keyword": keyword,
                "score": 0.0,
                "volume": 0,
                "growth": 0.0,
                "engagement": 0.0,
                "complaint_ratio": 0.0,
                "components": {},
            }

        # Extract items and signals
        items = [item for item, _ in items_signals]
        signals = [signal for _, signal in items_signals]

        # Volume: count of relevant items
        volume = len(items)

        # Growth: compare last week vs. previous weeks
        week_ago = now - timedelta(days=7)
        recent_count = sum(1 for item in items if item.created_at >= week_ago)
        older_count = volume - recent_count

        if older_count > 0:
            # Growth ratio
            weeks_ratio = (self.window_days - 7) / 7
            expected = older_count / weeks_ratio if weeks_ratio > 0 else older_count
            growth = recent_count / expected if expected > 0 else 1.0
        else:
            growth = 1.0

        # Engagement: average normalized engagement
        engagement_scores = [await calculate_engagement_score(item) for item in items]
        if engagement_scores:
            norm_engagement = normalize_scores(engagement_scores)
            engagement = float(np.mean(norm_engagement))
        else:
            engagement = 0.0

        # Complaint ratio
        complaint_count = sum(
            1 for signal in signals if signal.complaint >= settings.complaint_threshold
        )
        complaint_ratio = complaint_count / volume if volume > 0 else 0.0

        # Normalize components
        # Volume: normalize to 0-1 (assume max 1000 items)
        norm_volume = min(volume / 1000.0, 1.0)

        # Growth: cap at 3x, normalize
        norm_growth = min(growth / 3.0, 1.0)

        # Calculate final score (0-100)
        score = (
            self.weights["volume"] * norm_volume
            + self.weights["growth"] * norm_growth
            + self.weights["engagement"] * engagement
            + self.weights["complaint"] * complaint_ratio
        ) * 100

        return {
            "topic_id": topic_id,
            "keyword": keyword,
            "score": round(score, 2),
            "volume": volume,
            "growth": round(growth, 2),
            "engagement": round(engagement, 2),
            "complaint_ratio": round(complaint_ratio, 2),
            "components": {
                "norm_volume": round(norm_volume, 3),
                "norm_growth": round(norm_growth, 3),
                "norm_engagement": round(engagement, 3),
                "norm_complaint": round(complaint_ratio, 3),
            },
        }
