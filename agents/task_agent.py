import logging
from datetime import datetime, timedelta
from config import TASKS_FILE
from storage.json_store import read_data, write_data, append_item
from core.calendar_engine import parse_natural_datetime
from core.scheduler_utils import generate_task_id, humanize_datetime
from services.notification_service import schedule_reminder
from services.llm_service import ask_llm_json

logger = logging.getLogger(__name__)

CATEGORIES = ["study", "career", "personal", "health", "finance", "other"]


def handle(action: str, entities: dict, user_message: str, chat_id: int = 0) -> str:
    action = action.lower()

    if action in ("add", "create", "set", "remind", "reminder"):
        return _add_task(entities, user_message, chat_id)
    elif action in ("list", "show", "get", "view"):
        return _list_tasks(entities)
    elif action in ("done", "complete", "finish"):
        return _complete_task(entities)
    elif action in ("delete", "remove"):
        return _delete_task(entities)
    else:
        return _add_task(entities, user_message, chat_id)


def _add_task(entities: dict, user_message: str, chat_id: int) -> str:
    """Add a new task with optional reminder."""
    tasks = read_data(TASKS_FILE)
    if not isinstance(tasks, list):
        tasks = []

    # Extract details if needed
    if not entities.get("title") and not entities.get("task"):
        extracted = ask_llm_json(
            f"""Extract task details from: "{user_message}"
JSON: {{"title": "...", "datetime": "natural time or null", "category": "study|career|personal|health|finance|other", "priority": "high|medium|low"}}""",
            system="Extract task info. JSON only.",
        )
        if extracted:
            entities.update(extracted)

    title = entities.get("title") or entities.get("task") or user_message[:80]
    time_str = entities.get("datetime") or entities.get("remind_at") or entities.get("when") or ""
    category = entities.get("category", "other")
    priority = entities.get("priority", "medium")

    remind_at = None
    if time_str:
        remind_at = parse_natural_datetime(str(time_str))

    task_id = generate_task_id()
    task = {
        "id": task_id,
        "title": title,
        "category": category,
        "priority": priority,
        "done": False,
        "created_at": datetime.now().isoformat(),
        "remind_at": remind_at.isoformat() if remind_at else None,
    }
    tasks.append(task)
    write_data(TASKS_FILE, tasks)

    # Schedule reminder
    if remind_at and chat_id:
        schedule_reminder(task_id, chat_id, remind_at, title)

    if remind_at:
        return f"✅ Task saved: *{title}*\n⏰ I'll remind you {humanize_datetime(remind_at)}"
    return f"✅ Task saved: *{title}* [{category}]"


def _list_tasks(entities: dict) -> str:
    """List pending tasks, optionally filtered by category."""
    tasks = read_data(TASKS_FILE)
    if not isinstance(tasks, list) or not tasks:
        return "No tasks yet. Tell me what to add!"

    category = entities.get("category", "").lower()
    pending = [t for t in tasks if not t.get("done")]

    if category and category in CATEGORIES:
        pending = [t for t in pending if t.get("category") == category]

    if not pending:
        return "All caught up! No pending tasks. 🎉"

    priority_order = {"high": 0, "medium": 1, "low": 2}
    pending.sort(key=lambda t: priority_order.get(t.get("priority", "medium"), 1))

    lines = ["📋 *Your tasks:*"]
    for t in pending[:10]:
        icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(t.get("priority", "medium"), "•")
        remind = ""
        if t.get("remind_at"):
            try:
                dt = datetime.fromisoformat(t["remind_at"])
                remind = f" ⏰ {humanize_datetime(dt)}"
            except ValueError:
                pass
        lines.append(f"{icon} {t['title']}{remind}")

    if len(pending) > 10:
        lines.append(f"_...and {len(pending) - 10} more_")

    return "\n".join(lines)


def _complete_task(entities: dict) -> str:
    """Mark a task as done."""
    tasks = read_data(TASKS_FILE)
    if not isinstance(tasks, list):
        return "No tasks found."

    keyword = (entities.get("title") or entities.get("task") or "").lower()
    if not keyword:
        return "Which task did you complete?"

    for t in tasks:
        if keyword in t.get("title", "").lower():
            t["done"] = True
            t["completed_at"] = datetime.now().isoformat()
            write_data(TASKS_FILE, tasks)
            return f"✅ Marked done: *{t['title']}* — nice work! 💪"

    return f"No task found matching '{keyword}'."


def _delete_task(entities: dict) -> str:
    """Delete a task by keyword."""
    tasks = read_data(TASKS_FILE)
    if not isinstance(tasks, list):
        return "No tasks found."

    keyword = (entities.get("title") or entities.get("task") or "").lower()
    original_len = len(tasks)
    tasks = [t for t in tasks if keyword not in t.get("title", "").lower()]

    if len(tasks) < original_len:
        write_data(TASKS_FILE, tasks)
        return f"🗑️ Deleted task matching '{keyword}'."
    return f"No task found matching '{keyword}'."


def get_pending_tasks(category: str = None, limit: int = 5) -> list[dict]:
    """Public helper: return pending tasks for use by other agents."""
    tasks = read_data(TASKS_FILE)
    if not isinstance(tasks, list):
        return []
    pending = [t for t in tasks if not t.get("done")]
    if category:
        pending = [t for t in pending if t.get("category") == category]
    return pending[:limit]
