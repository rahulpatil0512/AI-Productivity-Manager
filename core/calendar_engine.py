import re
import logging
from datetime import datetime, timedelta, date, time
from typing import Optional
from services.llm_service import ask_llm_json

logger = logging.getLogger(__name__)


def parse_natural_datetime(text: str, reference: Optional[datetime] = None) -> Optional[datetime]:
    """
    Parse a natural language time expression into a datetime.
    Uses LLM for complex expressions, with fast-path regex for simple ones.
    """
    ref = reference or datetime.now()
    text = text.lower().strip()

    # ── Fast-path: pure date words (no time component) ──
    if text in ("today", "today's"):
        return ref.replace(hour=9, minute=0, second=0, microsecond=0)
    if text in ("tomorrow", "tomorrow's"):
        return (ref + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    if text in ("yesterday",):
        return (ref - timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)

    # ── Determine base date ──
    if "tomorrow" in text:
        base = ref + timedelta(days=1)
    elif "today" in text:
        base = ref
    elif "next week" in text:
        base = ref + timedelta(weeks=1)
    else:
        base = ref

    # ── Extract time component with regex ──
    time_match = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", text)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2) or 0)
        period = time_match.group(3)
        if period == "pm" and hour < 12:
            hour += 12
        elif period == "am" and hour == 12:
            hour = 0
        return base.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # ── If we identified a base date, use default time 9am ──
    if "tomorrow" in text or "today" in text or "next week" in text:
        return base.replace(hour=9, minute=0, second=0, microsecond=0)

    # ── Last resort: ask LLM ──
    prompt = f"""Parse this time expression into ISO 8601 datetime.
Current datetime: {ref.isoformat()}
Expression: "{text}"
Respond with JSON only: {{"datetime": "YYYY-MM-DDTHH:MM:SS"}}"""
    result = ask_llm_json(prompt)
    if result and "datetime" in result:
        try:
            return datetime.fromisoformat(result["datetime"])
        except ValueError:
            pass
    return None


def get_day_events(schedule: list[dict], target_date: date) -> list[dict]:
    """Filter schedule events for a specific date."""
    day_str = target_date.isoformat()
    return [
        e for e in schedule
        if e.get("date") == day_str or e.get("start", "").startswith(day_str)
    ]


def find_free_slots(
    schedule: list[dict],
    target_date: date,
    duration_minutes: int = 60,
    work_start: int = 9,
    work_end: int = 21,
    buffer_minutes: int = 15,
) -> list[dict]:
    """
    Find available time slots on a given date.
    Returns list of {"start": datetime, "end": datetime} dicts.
    """
    day_events = get_day_events(schedule, target_date)

    # Build busy intervals
    busy: list[tuple[datetime, datetime]] = []
    for event in day_events:
        try:
            start = datetime.fromisoformat(event["start"])
            end = datetime.fromisoformat(event["end"])
            # Add buffer around events
            busy.append((
                start - timedelta(minutes=buffer_minutes),
                end + timedelta(minutes=buffer_minutes),
            ))
        except (KeyError, ValueError):
            pass

    busy.sort(key=lambda x: x[0])

    # Merge overlapping busy intervals
    merged: list[tuple[datetime, datetime]] = []
    for interval in busy:
        if merged and interval[0] <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], interval[1]))
        else:
            merged.append(list(interval))
    merged = [tuple(m) for m in merged]

    # Scan through the workday for free slots
    free_slots = []
    cursor = datetime.combine(target_date, time(work_start, 0))
    day_end = datetime.combine(target_date, time(work_end, 0))

    for busy_start, busy_end in merged:
        if cursor + timedelta(minutes=duration_minutes) <= busy_start:
            free_slots.append({"start": cursor, "end": busy_start})
        cursor = max(cursor, busy_end)

    if cursor + timedelta(minutes=duration_minutes) <= day_end:
        free_slots.append({"start": cursor, "end": day_end})

    # Filter slots that are long enough
    return [
        s for s in free_slots
        if (s["end"] - s["start"]).total_seconds() / 60 >= duration_minutes
    ]


def suggest_slot(free_slots: list[dict], duration_minutes: int = 60) -> Optional[dict]:
    """Pick the best slot (first available in working hours)."""
    for slot in free_slots:
        proposed_start = slot["start"]
        proposed_end = proposed_start + timedelta(minutes=duration_minutes)
        if proposed_end <= slot["end"]:
            return {"start": proposed_start, "end": proposed_end}
    return None


def format_event_list(events: list[dict]) -> str:
    """Format a list of schedule events into a human-readable string."""
    if not events:
        return "Nothing scheduled."
    lines = []
    for e in sorted(events, key=lambda x: x.get("start", "")):
        start = e.get("start", "?")
        title = e.get("title", "Untitled")
        try:
            dt = datetime.fromisoformat(start)
            start_fmt = dt.strftime("%I:%M %p")
        except ValueError:
            start_fmt = start
        lines.append(f"• {start_fmt} — {title}")
    return "\n".join(lines)
