import logging
from datetime import datetime
from config import CONTEXT_FILE
from storage.json_store import read_data, write_data
from services.llm_service import ask_llm

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("patterns", "habits", "learn", "analyze"):
        return _analyze_patterns()
    elif action in ("tip", "recommendation", "improve"):
        return _personalized_tip()
    else:
        return _personalized_tip()


def record_interaction(intent: str, agent: str):
    """Record every user interaction for pattern learning."""
    context = read_data(CONTEXT_FILE)
    if not isinstance(context, dict):
        context = {}

    history = context.get("interaction_history", [])
    history.append({
        "intent": intent,
        "agent": agent,
        "timestamp": datetime.now().isoformat(),
        "hour": datetime.now().hour,
        "weekday": datetime.now().weekday(),
    })
    # Keep last 200 interactions
    context["interaction_history"] = history[-200:]
    write_data(CONTEXT_FILE, context)


def _analyze_patterns() -> str:
    """Analyze usage patterns."""
    context = read_data(CONTEXT_FILE)
    if not isinstance(context, dict):
        return "Not enough data yet. Keep using the assistant!"

    history = context.get("interaction_history", [])
    if len(history) < 5:
        return "I need more interactions to detect patterns. Keep using me!"

    # Agent frequency
    agent_freq: dict = {}
    for item in history:
        a = item.get("agent", "unknown")
        agent_freq[a] = agent_freq.get(a, 0) + 1

    # Hour frequency
    hour_freq: dict = {}
    for item in history:
        h = item.get("hour", 0)
        bucket = f"{h:02d}:00"
        hour_freq[bucket] = hour_freq.get(bucket, 0) + 1

    top_agent = max(agent_freq, key=agent_freq.get)
    top_hour = max(hour_freq, key=hour_freq.get)

    lines = [
        "📊 *Your Usage Patterns:*",
        f"🔝 Most used: {top_agent} agent",
        f"⏰ Most active at: {top_hour}",
        f"📅 Total interactions: {len(history)}",
    ]

    for agent, count in sorted(agent_freq.items(), key=lambda x: -x[1])[:5]:
        pct = round((count / len(history)) * 100)
        lines.append(f"  • {agent}: {count}× ({pct}%)")

    return "\n".join(lines)


def _personalized_tip() -> str:
    """Give a personalized productivity tip based on patterns."""
    context = read_data(CONTEXT_FILE)
    if not isinstance(context, dict):
        return "Use the assistant more so I can personalize tips for you!"

    history = context.get("interaction_history", [])
    agent_freq: dict = {}
    for item in history:
        a = item.get("agent", "unknown")
        agent_freq[a] = agent_freq.get(a, 0) + 1

    top_agent = max(agent_freq, key=agent_freq.get) if agent_freq else "task"
    hour = datetime.now().hour

    prompt = f"""A student uses their AI assistant frequently for: {top_agent}.
Current time: {hour}:00
Give ONE personalized, specific tip to improve their student life. Max 2 sentences."""

    tip = ask_llm(prompt, system="Practical student life coach. Short and specific.", max_tokens=100)
    return f"💡 *Personalized tip:*\n{tip}"
