import logging
from datetime import datetime, timedelta, date
from services.llm_service import ask_llm
from agents.task_agent import get_pending_tasks
from agents.career_agent import get_top_jobs
from agents import scheduler_agent

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("generate", "create", "plan", "show", "get", "this week"):
        return _generate_plan(entities)
    else:
        return _generate_plan(entities)


def _generate_plan(entities: dict) -> str:
    """Generate a structured weekly plan."""
    today = date.today()
    pending_tasks = get_pending_tasks(limit=8)
    study_tasks = get_pending_tasks(category="study", limit=4)
    career_tasks = get_pending_tasks(category="career", limit=3)

    task_list = "\n".join([f"- {t['title']}" for t in pending_tasks]) or "None"
    study_list = "\n".join([f"- {t['title']}" for t in study_tasks]) or "None"
    career_list = "\n".join([f"- {t['title']}" for t in career_tasks]) or "None"

    prompt = f"""Create a practical weekly study/life plan for a student.
Week starting: {today.strftime('%A, %B %d')}

Pending tasks: {task_list}
Study tasks: {study_list}
Career tasks: {career_list}

Structure the week to include:
- Study blocks (2-3 per day)
- Job search time (1hr/day)
- Exercise (30-45 min)
- Personal time
- Review/planning on Sunday

Make it realistic, not overwhelming. Format day by day with times."""

    plan = ask_llm(
        prompt,
        system="You create practical, realistic weekly plans for students. Be specific with times.",
        max_tokens=800,
    )

    week_label = f"Week of {today.strftime('%b %d')}"
    return f"📅 *{week_label} — Your Plan:*\n\n{plan}"
