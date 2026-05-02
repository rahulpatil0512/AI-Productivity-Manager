import logging
from datetime import datetime, timedelta
from config import CONTEXT_FILE
from storage.json_store import read_data, write_data
from agents.task_agent import get_pending_tasks
from services.llm_service import ask_llm

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("check", "status", "how"):
        return _productivity_check()
    elif action in ("focus", "pomodoro", "work"):
        return _focus_mode(entities)
    elif action in ("suggest", "what", "next"):
        return _suggest_next_task()
    else:
        return _productivity_check()


def _productivity_check() -> str:
    """Give a productivity status summary."""
    context = read_data(CONTEXT_FILE)
    pending = get_pending_tasks()
    high_priority = [t for t in pending if t.get("priority") == "high"]
    overdue = []
    now = datetime.now()
    for t in pending:
        remind_at = t.get("remind_at")
        if remind_at:
            try:
                if datetime.fromisoformat(remind_at) < now:
                    overdue.append(t)
            except ValueError:
                pass

    lines = ["⚡ *Productivity Check*"]
    lines.append(f"📋 Pending tasks: {len(pending)}")
    lines.append(f"🔴 High priority: {len(high_priority)}")
    if overdue:
        lines.append(f"⏰ Overdue: {len(overdue)}")
        for t in overdue[:3]:
            lines.append(f"  • {t['title']}")

    if not pending:
        lines.append("\n🎉 All clear! Great job staying on top of things.")
    elif high_priority:
        lines.append(f"\n👉 Focus on: *{high_priority[0]['title']}*")

    return "\n".join(lines)


def _focus_mode(entities: dict) -> str:
    """Set up a Pomodoro focus session."""
    duration = int(entities.get("duration_minutes", 25))
    task = get_pending_tasks(limit=1)
    task_name = task[0]["title"] if task else "your work"

    return (
        f"🍅 *Focus Mode: {duration} min*\n"
        f"📌 Working on: {task_name}\n\n"
        f"Rules:\n"
        f"• Phone on silent\n"
        f"• One task only\n"
        f"• No social media\n\n"
        f"I'll check in with you after {duration} minutes! 💪"
    )


def _suggest_next_task() -> str:
    """Suggest what to work on next."""
    tasks = get_pending_tasks(limit=10)
    if not tasks:
        return "No tasks pending. Enjoy your free time! 🎉"

    task_text = "\n".join([
        f"- {t['title']} [{t.get('priority', 'medium')}] [{t.get('category', 'other')}]"
        for t in tasks
    ])

    prompt = f"""Given these pending tasks, suggest the SINGLE best one to work on RIGHT NOW.
Consider: priority, category balance, time of day ({datetime.now().strftime('%H:%M')}).

Tasks:
{task_text}

Respond with: the task name, and ONE sentence explaining why. Be direct."""

    suggestion = ask_llm(
        prompt,
        system="You are a practical productivity coach. Be direct and brief.",
        max_tokens=100,
    )
    return f"👉 *Next up:*\n{suggestion}"
