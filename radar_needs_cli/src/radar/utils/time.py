"""Time and date utilities."""
import re
from datetime import datetime, timedelta
from typing import Tuple


def parse_time_window(window: str) -> Tuple[datetime, datetime]:
    """
    Parse time window string like '7d', '30d', '24h' to (since, until).

    Args:
        window: Time window string (e.g., '7d', '30d', '24h')

    Returns:
        Tuple of (since, until) datetimes
    """
    now = datetime.utcnow()

    # Match pattern like '7d', '30d', '24h', '1w'
    match = re.match(r"^(\d+)([hdwm])$", window.lower())
    if not match:
        raise ValueError(f"Invalid time window format: {window}. Use format like '7d', '30d', '24h'")

    amount, unit = match.groups()
    amount = int(amount)

    if unit == "h":
        delta = timedelta(hours=amount)
    elif unit == "d":
        delta = timedelta(days=amount)
    elif unit == "w":
        delta = timedelta(weeks=amount)
    elif unit == "m":
        delta = timedelta(days=amount * 30)  # Approximate
    else:
        raise ValueError(f"Unknown time unit: {unit}")

    since = now - delta
    return since, now


def parse_since_until(
    since: str | None = None,
    until: str | None = None,
) -> Tuple[datetime | None, datetime | None]:
    """
    Parse since/until parameters.

    Args:
        since: Time window (e.g., '7d') or ISO datetime string
        until: 'now' or ISO datetime string

    Returns:
        Tuple of (since, until) datetimes (can be None)
    """
    since_dt = None
    until_dt = None

    if since:
        # Try parsing as time window first
        if re.match(r"^\d+[hdwm]$", since.lower()):
            since_dt, _ = parse_time_window(since)
        else:
            # Try parsing as ISO datetime
            try:
                since_dt = datetime.fromisoformat(since)
            except ValueError:
                raise ValueError(f"Invalid since format: {since}")

    if until:
        if until.lower() == "now":
            until_dt = datetime.utcnow()
        else:
            try:
                until_dt = datetime.fromisoformat(until)
            except ValueError:
                raise ValueError(f"Invalid until format: {until}")

    return since_dt, until_dt


def format_datetime(dt: datetime | None) -> str:
    """Format datetime for display."""
    if dt is None:
        return "N/A"
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def get_default_window() -> Tuple[datetime, datetime]:
    """Get default time window (14 days)."""
    return parse_time_window("14d")
