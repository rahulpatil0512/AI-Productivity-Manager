import logging
from datetime import datetime, date, timedelta
from services.llm_service import ask_llm
from agents import scheduler_agent

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("suggest", "recommend", "idea", "what"):
        return _suggest_activity(entities, user_message)
    elif action in ("schedule", "add", "book"):
        return _schedule_activity(entities)
    else:
        return _suggest_activity(entities, user_message)


def _suggest_activity(entities: dict, user_message: str) -> str:
    """Suggest an activity based on context."""
    mood = entities.get("mood") or entities.get("feeling") or ""
    activity_type = entities.get("type") or entities.get("activity") or ""
    duration = entities.get("duration_minutes", 60)

    prompt = f"""Suggest 3 activities for a student.
Mood: {mood or 'neutral'}
Type preference: {activity_type or 'any (exercise, social, study, creative, rest)'}
Available time: {duration} minutes

Be specific and practical. Format as a short numbered list."""

    result = ask_llm(
        prompt,
        system="You suggest helpful, realistic activities for students. Be brief and practical.",
        max_tokens=250,
    )

    # Check today's availability
    today = date.today()
    slot = scheduler_agent.get_free_slot_for_date(today, duration_minutes=int(duration))
    slot_note = ""
    if slot:
        slot_note = f"\n\n📅 You're free at {slot['start'].strftime('%I:%M %p')} today!"

    return f"🎯 *Activity suggestions:*\n\n{result}{slot_note}"


def _schedule_activity(entities: dict) -> str:
    """Schedule a suggested activity."""
    activity = entities.get("activity") or entities.get("title") or "Activity"
    entities["title"] = activity
    return scheduler_agent.handle("create", entities, f"Schedule {activity}")
