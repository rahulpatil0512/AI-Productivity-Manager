from datetime import datetime, timedelta, date
from typing import Optional


def next_weekday(weekday_name: str, reference: Optional[datetime] = None) -> date:
    """
    Return the date of the next occurrence of a weekday name.
    weekday_name: 'monday', 'tuesday', etc.
    """
    days = {
        "monday": 0, "tuesday": 1, "wednesday": 2,
        "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6,
    }
    ref = reference or datetime.now()
    target = days.get(weekday_name.lower(), 0)
    current = ref.weekday()
    delta = (target - current) % 7
    if delta == 0:
        delta = 7  # Always next occurrence, not today
    return (ref + timedelta(days=delta)).date()


def humanize_datetime(dt: datetime) -> str:
    """Convert datetime to a friendly human-readable string."""
    now = datetime.now()
    delta = dt.date() - now.date()

    if delta.days == 0:
        day_str = "today"
    elif delta.days == 1:
        day_str = "tomorrow"
    elif 2 <= delta.days <= 6:
        day_str = dt.strftime("%A")
    else:
        day_str = dt.strftime("%b %d")

    time_str = dt.strftime("%I:%M %p").lstrip("0")
    return f"{day_str} at {time_str}"


def duration_label(minutes: int) -> str:
    """Convert minutes to a human duration string."""
    if minutes < 60:
        return f"{minutes} min"
    hours = minutes // 60
    mins = minutes % 60
    if mins == 0:
        return f"{hours}h"
    return f"{hours}h {mins}m"


def generate_event_id() -> str:
    """Generate a unique event ID based on timestamp."""
    return f"evt_{int(datetime.now().timestamp() * 1000)}"


def generate_task_id() -> str:
    """Generate a unique task ID."""
    return f"tsk_{int(datetime.now().timestamp() * 1000)}"


def is_past(dt: datetime) -> bool:
    return dt < datetime.now()
