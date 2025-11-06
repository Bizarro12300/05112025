"""Hit generation (keyword suggestions)."""
from collections import Counter
from datetime import datetime, timedelta
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from radar.models import Item
from radar.nlp.keyphrases import extract_keyphrases
from radar.utils.log import get_logger

logger = get_logger(__name__)


async def generate_hits(
    session: AsyncSession,
    categories: List[str] | None = None,
    window_days: int = 30,
    top_n: int = 20,
) -> List[dict]:
    """
    Generate keyword suggestions (hits) from recent data.

    Args:
        session: Database session
        categories: Categories/subreddits to focus on
        window_days: Time window in days
        top_n: Number of hits to return

    Returns:
        List of hit dicts with keyword, momentum, source, example
    """
    now = datetime.utcnow()
    window_start = now - timedelta(days=window_days)

    # Query recent items from key sources
    sources = ["reddit", "producthunt", "gtrends"]

    query = select(Item).where(
        (Item.created_at >= window_start) & (Item.source.in_(sources))
    )

    result = await session.execute(query)
    items = result.scalars().all()

    if not items:
        logger.warning("No recent items found for hit generation")
        return []

    # Extract keywords from titles and texts
    keyword_freq = Counter()
    keyword_examples = {}

    for item in items:
        text = f"{item.title or ''} {item.text or ''}"
        keyphrases = extract_keyphrases(text, max_keyphrases=5, use_yake=False)

        for kp in keyphrases:
            phrase = kp["phrase"]
            if len(phrase) >= 3:  # Skip very short phrases
                keyword_freq[phrase] += 1
                if phrase not in keyword_examples:
                    keyword_examples[phrase] = {
                        "title": item.title,
                        "source": item.source,
                        "url": item.url,
                    }

    # Calculate momentum (simplified: frequency in window)
    # In production, compare with previous periods
    hits = []
    for keyword, freq in keyword_freq.most_common(top_n * 2):
        # Simple momentum: normalized frequency
        momentum = min(freq / 100.0, 1.0)  # Cap at 1.0

        example = keyword_examples.get(keyword, {})

        hits.append(
            {
                "keyword": keyword,
                "frequency": freq,
                "momentum": round(momentum, 3),
                "example_title": example.get("title", ""),
                "example_source": example.get("source", ""),
                "example_url": example.get("url", ""),
            }
        )

    # Sort by momentum and take top N
    hits.sort(key=lambda x: x["momentum"], reverse=True)
    return hits[:top_n]


def format_hits_for_display(hits: List[dict]) -> str:
    """
    Format hits for console display.

    Args:
        hits: List of hit dicts

    Returns:
        Formatted string
    """
    if not hits:
        return "No hits generated."

    lines = ["\nSugerencias de palabras clave (Hits):\n"]
    lines.append(
        f"{'#':<4} {'Keyword':<30} {'Freq':<6} {'Momentum':<10} {'Example':<40}"
    )
    lines.append("-" * 100)

    for i, hit in enumerate(hits, 1):
        keyword = hit["keyword"][:28]
        freq = hit["frequency"]
        momentum = f"{hit['momentum']:.2f}"
        example = hit["example_title"][:38] if hit["example_title"] else "N/A"

        lines.append(f"{i:<4} {keyword:<30} {freq:<6} {momentum:<10} {example:<40}")

    return "\n".join(lines)
