from datetime import datetime


def charging_priority_score(
    *,
    now: datetime,
    requested_at: datetime,
    need_by: datetime | None,
    battery_pct: float | None,
) -> float:
    """Score a waiting request from 0 to 100; higher scores go first."""
    battery = (100 - battery_pct) / 100 if battery_pct is not None else 0
    urgency = 0.0
    if need_by is not None:
        remaining_minutes = max(0, (need_by - now).total_seconds() / 60)
        urgency = 60 / (60 + remaining_minutes)

    waited_minutes = max(0, (now - requested_at).total_seconds() / 60)
    waiting = waited_minutes / (60 + waited_minutes)
    return 50 * battery + 35 * urgency + 15 * waiting
