import asyncio
import logging
from datetime import datetime, timedelta
from typing import Callable, Awaitable
from config import TASKS_FILE
from storage.json_store import read_data, update_item

logger = logging.getLogger(__name__)

# Registry: list of {"task_id": ..., "chat_id": ..., "remind_at": ISO str, "message": ...}
_reminder_queue: list[dict] = []


def schedule_reminder(task_id: str, chat_id: int, remind_at: datetime, message: str):
    """Add a reminder to the in-memory queue."""
    _reminder_queue.append(
        {
            "task_id": task_id,
            "chat_id": chat_id,
            "remind_at": remind_at.isoformat(),
            "message": message,
            "fired": False,
        }
    )
    logger.info(f"Reminder scheduled: {task_id} at {remind_at}")


async def run_reminder_loop(send_fn: Callable[[int, str], Awaitable[bool]]):
    """
    Background loop that fires reminders when their time comes.
    Pass in the send_message function from telegram_service.
    """
    logger.info("Reminder loop started.")
    while True:
        now = datetime.now()
        for reminder in _reminder_queue:
            if reminder["fired"]:
                continue
            remind_at = datetime.fromisoformat(reminder["remind_at"])
            if now >= remind_at:
                try:
                    await send_fn(reminder["chat_id"], f"⏰ Reminder: {reminder['message']}")
                    reminder["fired"] = True
                    logger.info(f"Reminder fired: {reminder['task_id']}")
                except Exception as e:
                    logger.error(f"Reminder send error: {e}")
        # Prune fired reminders older than 1 hour
        cutoff = (now - timedelta(hours=1)).isoformat()
        _reminder_queue[:] = [
            r for r in _reminder_queue
            if not r["fired"] or r["remind_at"] > cutoff
        ]
        await asyncio.sleep(30)  # Check every 30 seconds


def load_reminders_from_tasks(chat_id: int):
    """Reload pending reminders from tasks.json on startup."""
    tasks = read_data(TASKS_FILE)
    now = datetime.now()
    for task in tasks:
        remind_at_str = task.get("remind_at")
        if not remind_at_str or task.get("done"):
            continue
        try:
            remind_at = datetime.fromisoformat(remind_at_str)
            if remind_at > now:
                schedule_reminder(task["id"], chat_id, remind_at, task.get("title", "Task due"))
        except (ValueError, KeyError):
            pass
