import logging
from datetime import datetime, timedelta
from typing import Optional
from config import SCHEDULE_FILE
from storage.json_store import read_data, write_data, append_item
from core.calendar_engine import (
    parse_natural_datetime,
    find_free_slots,
    suggest_slot,
    format_event_list,
    get_day_events,
)
from core.conflict_checker import check_conflicts
from core.scheduler_utils import (
    humanize_datetime,
    generate_event_id,
    duration_label,
)
from services.llm_service import ask_llm_json, ask_llm

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    """Main entry point for the scheduler agent."""
    action = action.lower()

    if action in ("create", "add", "schedule", "set"):
        return _create_event(entities, user_message)
    elif action in ("list", "view", "show", "get"):
        return _list_events(entities)
    elif action in ("delete", "remove", "cancel"):
        return _delete_event(entities)
    elif action in ("find_slot", "availability", "free"):
        return _find_availability(entities)
    else:
        return _create_event(entities, user_message)


def _create_event(entities: dict, user_message: str) -> str:
    """Create a new calendar event."""
    schedule = read_data(SCHEDULE_FILE)
    if not isinstance(schedule, list):
        schedule = []

    # Extract event details via LLM if not provided
    if not entities.get("datetime") and not entities.get("title"):
        extraction = ask_llm_json(
            f"""Extract event info from this message: "{user_message}"
Respond with JSON: {{"title": "...", "datetime": "natural time string", "duration_minutes": 60}}""",
            system="You extract calendar event info. Respond with JSON only.",
        )
        if extraction:
            entities.update(extraction)

    title = entities.get("title") or entities.get("event") or "Event"
    time_str = entities.get("datetime") or entities.get("time") or entities.get("when", "")
    duration_min = int(entities.get("duration_minutes", 60))

    start_dt = parse_natural_datetime(str(time_str)) if time_str else None
    if not start_dt:
        return "When should I schedule this? (e.g. 'tomorrow at 3 PM')"

    end_dt = start_dt + timedelta(minutes=duration_min)

    # Conflict check
    conflict = check_conflicts(schedule, start_dt, end_dt)
    if conflict["has_conflict"] and conflict["conflict_type"] == "hard":
        return (
            f"⚠️ Conflict: {conflict['reason']}\n"
            f"💡 {conflict['suggestion']}\n"
            "Want me to use the suggested time instead?"
        )

    event = {
        "id": generate_event_id(),
        "title": title,
        "start": start_dt.isoformat(),
        "end": end_dt.isoformat(),
        "date": start_dt.date().isoformat(),
        "duration_minutes": duration_min,
        "created_at": datetime.now().isoformat(),
    }

    schedule.append(event)
    write_data(SCHEDULE_FILE, schedule)

    conflict_note = f"\n⚠️ Soft note: {conflict['reason']}" if conflict["has_conflict"] else ""
    return (
        f"✅ Scheduled *{title}*\n"
        f"📅 {humanize_datetime(start_dt)} ({duration_label(duration_min)})"
        f"{conflict_note}"
    )


def _list_events(entities: dict) -> str:
    """List events for a given day."""
    schedule = read_data(SCHEDULE_FILE)
    if not isinstance(schedule, list):
        schedule = []

    time_str = entities.get("datetime") or entities.get("date") or "today"
    target_dt = parse_natural_datetime(str(time_str)) or datetime.now()
    target_date = target_dt.date()

    events = get_day_events(schedule, target_date)
    if not events:
        return f"Nothing on your schedule for {target_date.strftime('%A, %b %d')}."

    header = f"📅 *{target_date.strftime('%A, %b %d')}*\n"
    return header + format_event_list(events)


def _delete_event(entities: dict) -> str:
    """Delete an event by title keyword."""
    schedule = read_data(SCHEDULE_FILE)
    if not isinstance(schedule, list):
        return "No schedule found."

    keyword = (entities.get("title") or entities.get("event") or "").lower()
    if not keyword:
        return "Which event do you want to remove?"

    original_len = len(schedule)
    schedule = [
        e for e in schedule
        if keyword not in e.get("title", "").lower()
    ]

    if len(schedule) < original_len:
        write_data(SCHEDULE_FILE, schedule)
        return f"✅ Removed event matching '{keyword}'."
    return f"No event found matching '{keyword}'."


def _find_availability(entities: dict) -> str:
    """Find free slots on a given day."""
    schedule = read_data(SCHEDULE_FILE)
    if not isinstance(schedule, list):
        schedule = []

    time_str = entities.get("datetime") or entities.get("date") or "today"
    target_dt = parse_natural_datetime(str(time_str)) or datetime.now()
    target_date = target_dt.date()
    duration_min = int(entities.get("duration_minutes", 60))

    slots = find_free_slots(schedule, target_date, duration_minutes=duration_min)
    if not slots:
        return f"No free slots on {target_date.strftime('%A')} for {duration_label(duration_min)}."

    lines = [f"🕐 Free slots on *{target_date.strftime('%A, %b %d')}*:"]
    for slot in slots[:4]:
        lines.append(
            f"• {slot['start'].strftime('%I:%M %p')} – {slot['end'].strftime('%I:%M %p')}"
        )
    return "\n".join(lines)


def get_free_slot_for_date(target_date, duration_minutes: int = 60) -> Optional[dict]:
    """Public helper for orchestrator: find a slot for scheduling a task."""
    schedule = read_data(SCHEDULE_FILE)
    if not isinstance(schedule, list):
        schedule = []
    slots = find_free_slots(schedule, target_date, duration_minutes=duration_minutes)
    return suggest_slot(slots, duration_minutes)
