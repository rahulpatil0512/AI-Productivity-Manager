from datetime import datetime, timedelta
from typing import Optional


def check_conflicts(schedule: list[dict], new_start: datetime, new_end: datetime) -> dict:
    """
    Check whether a proposed event conflicts with existing schedule.
    Returns:
        {
            "has_conflict": bool,
            "conflict_type": "hard" | "soft" | None,
            "conflicting_events": [...],
            "reason": str,
            "suggestion": str
        }
    """
    conflicts = []

    for event in schedule:
        try:
            ev_start = datetime.fromisoformat(event["start"])
            ev_end = datetime.fromisoformat(event["end"])
        except (KeyError, ValueError):
            continue

        # Hard conflict: direct overlap
        if new_start < ev_end and new_end > ev_start:
            conflicts.append({"event": event, "type": "hard"})
            continue

        # Soft conflict: less than 15 mins gap
        gap_before = (ev_start - new_end).total_seconds() / 60
        gap_after = (new_start - ev_end).total_seconds() / 60
        if 0 <= gap_before < 15 or 0 <= gap_after < 15:
            conflicts.append({"event": event, "type": "soft"})

    hard = [c for c in conflicts if c["type"] == "hard"]
    soft = [c for c in conflicts if c["type"] == "soft"]

    if hard:
        conflicting_titles = [c["event"].get("title", "Untitled") for c in hard]
        suggestion_time = _suggest_alternative(schedule, new_start, new_end)
        return {
            "has_conflict": True,
            "conflict_type": "hard",
            "conflicting_events": hard,
            "reason": f"Overlaps with: {', '.join(conflicting_titles)}",
            "suggestion": f"Try {suggestion_time}" if suggestion_time else "No free slot found today.",
        }

    if soft:
        conflicting_titles = [c["event"].get("title", "Untitled") for c in soft]
        return {
            "has_conflict": True,
            "conflict_type": "soft",
            "conflicting_events": soft,
            "reason": f"Very little gap before/after: {', '.join(conflicting_titles)}",
            "suggestion": "You might want a short break, but it's manageable.",
        }

    return {
        "has_conflict": False,
        "conflict_type": None,
        "conflicting_events": [],
        "reason": "",
        "suggestion": "",
    }


def _suggest_alternative(
    schedule: list[dict], original_start: datetime, original_end: datetime
) -> Optional[str]:
    """Suggest the next available slot on the same day."""
    duration = original_end - original_start
    # Try up to 4 hours later in 30-min increments
    cursor = original_end + timedelta(minutes=30)
    for _ in range(8):
        candidate_end = cursor + duration
        result = check_conflicts(schedule, cursor, candidate_end)
        if not result["has_conflict"]:
            return cursor.strftime("%I:%M %p")
        cursor += timedelta(minutes=30)
    return None
