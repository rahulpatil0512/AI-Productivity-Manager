import logging
from datetime import datetime
from typing import Optional
from config import CONTEXT_FILE
from storage.json_store import read_data, write_data
from services.llm_service import classify_intent
from agents import learning_agent

logger = logging.getLogger(__name__)

# Lazy imports to avoid circular dependencies
def _get_agent(name: str):
    """Lazily import and return an agent module."""
    import importlib
    mapping = {
        "scheduler": "agents.scheduler_agent",
        "task": "agents.task_agent",
        "career": "agents.career_agent",
        "resume": "agents.resume_agent",
        "expense": "agents.expense_agent",
        "finance": "agents.finance_agent",
        "grocery": "agents.grocery_agent",
        "social": "agents.social_agent",
        "communication": "agents.communication_agent",
        "activity": "agents.activity_agent",
        "weekly_planner": "agents.weekly_planner_agent",
        "productivity": "agents.productivity_agent",
        "learning": "agents.learning_agent",
    }
    module_path = mapping.get(name.lower())
    if module_path:
        return importlib.import_module(module_path)
    return None


# ── Context Management ──────────────────────────────────────────────────────

def _load_context(chat_id: int) -> dict:
    """Load the conversation context for a user."""
    all_context = read_data(CONTEXT_FILE)
    if not isinstance(all_context, dict):
        all_context = {}
    return all_context.get(str(chat_id), {
        "history": [],
        "last_intent": None,
        "last_agent": None,
        "pending_confirmation": None,
    })


def _save_context(chat_id: int, context: dict):
    """Persist the conversation context."""
    all_context = read_data(CONTEXT_FILE)
    if not isinstance(all_context, dict):
        all_context = {}
    # Keep only last 10 turns to avoid bloat
    context["history"] = context.get("history", [])[-10:]
    all_context[str(chat_id)] = context
    write_data(CONTEXT_FILE, all_context)


def _context_summary(context: dict) -> str:
    """Build a short text summary of recent context for the LLM."""
    history = context.get("history", [])[-4:]
    lines = []
    for turn in history:
        lines.append(f"User: {turn.get('user', '')}")
        lines.append(f"Bot: {turn.get('bot', '')[:100]}")
    return "\n".join(lines)


# ── Main Orchestration ──────────────────────────────────────────────────────

async def process_message(
    chat_id: int,
    user_message: str,
    image_bytes: Optional[bytes] = None,
) -> str:
    """
    Main entry point. Receives a message, routes to the correct agent,
    and returns a response string.
    """
    context = _load_context(chat_id)
    context_summary = _context_summary(context)

    # ── Handle image input via OCR ──────────────────────────────────────────
    image_text = None
    if image_bytes:
        from services.ocr_service import extract_text_from_image
        image_text = extract_text_from_image(image_bytes)
        if image_text:
            user_message = f"[Image content]: {image_text}\n{user_message}"
        else:
            user_message = f"[Image received - OCR unavailable] {user_message}"

    # ── Handle pending confirmation ─────────────────────────────────────────
    pending = context.get("pending_confirmation")
    if pending:
        response = _handle_confirmation(pending, user_message, chat_id)
        if response:
            context["pending_confirmation"] = None
            _record_turn(context, user_message, response)
            _save_context(chat_id, context)
            return response

    # ── Classify intent ─────────────────────────────────────────────────────
    intent = classify_intent(user_message, context=context_summary)
    agent_name = intent.get("agent", "communication")
    action = intent.get("action", "respond")
    entities = intent.get("entities", {})
    needs_clarification = intent.get("clarification_needed", False)
    clarification_q = intent.get("clarification_question", "")
    secondary_agents = intent.get("secondary_agents", [])

    # Record for learning
    learning_agent.record_interaction(action, agent_name)

    # ── Handle clarification ────────────────────────────────────────────────
    if needs_clarification and clarification_q:
        context["pending_confirmation"] = {
            "type": "clarification",
            "agent": agent_name,
            "action": action,
            "entities": entities,
            "question": clarification_q,
        }
        _record_turn(context, user_message, clarification_q)
        _save_context(chat_id, context)
        return clarification_q

    # ── Multi-agent orchestration ───────────────────────────────────────────
    response = _route_to_agent(
        agent_name, action, entities, user_message, chat_id, image_text, context_summary
    )

    # Handle secondary agents
    if secondary_agents:
        secondary_responses = []
        for sec_agent in secondary_agents[:2]:  # Max 2 secondary
            sec_resp = _route_to_agent(
                sec_agent, "auto", entities, user_message, chat_id, image_text, context_summary
            )
            if sec_resp and sec_resp != response:
                secondary_responses.append(sec_resp)
        if secondary_responses:
            response = response + "\n\n" + "\n\n".join(secondary_responses)

    _record_turn(context, user_message, response)
    context["last_intent"] = action
    context["last_agent"] = agent_name
    _save_context(chat_id, context)
    return response


def _route_to_agent(
    agent_name: str,
    action: str,
    entities: dict,
    user_message: str,
    chat_id: int,
    image_text: Optional[str],
    context_summary: str,
) -> str:
    """Route to the appropriate agent and get a response."""
    try:
        if agent_name == "scheduler":
            agent = _get_agent("scheduler")
            return agent.handle(action, entities, user_message)

        elif agent_name == "task":
            agent = _get_agent("task")
            return agent.handle(action, entities, user_message, chat_id=chat_id)

        elif agent_name == "career":
            agent = _get_agent("career")
            return agent.handle(action, entities, user_message)

        elif agent_name == "resume":
            agent = _get_agent("resume")
            return agent.handle(action, entities, user_message)

        elif agent_name == "expense":
            agent = _get_agent("expense")
            return agent.handle(action, entities, user_message, image_text=image_text)

        elif agent_name == "finance":
            agent = _get_agent("finance")
            return agent.handle(action, entities, user_message)

        elif agent_name == "grocery":
            agent = _get_agent("grocery")
            return agent.handle(action, entities, user_message)

        elif agent_name == "social":
            agent = _get_agent("social")
            return agent.handle(action, entities, user_message)

        elif agent_name == "activity":
            agent = _get_agent("activity")
            return agent.handle(action, entities, user_message)

        elif agent_name == "weekly_planner":
            agent = _get_agent("weekly_planner")
            return agent.handle(action, entities, user_message)

        elif agent_name == "productivity":
            agent = _get_agent("productivity")
            return agent.handle(action, entities, user_message)

        elif agent_name == "learning":
            agent = _get_agent("learning")
            return agent.handle(action, entities, user_message)

        else:
            # Default: communication agent
            agent = _get_agent("communication")
            return agent.handle(action, entities, user_message, context=context_summary)

    except Exception as e:
        logger.error(f"Agent error [{agent_name}]: {e}", exc_info=True)
        return "Something went wrong on my end. Try rephrasing?"


def _handle_confirmation(pending: dict, user_message: str, chat_id: int) -> Optional[str]:
    """Handle a pending confirmation or clarification response."""
    msg_lower = user_message.lower().strip()
    confirm_words = {"yes", "yeah", "yep", "sure", "ok", "okay", "do it", "go ahead", "confirm"}
    deny_words = {"no", "nope", "cancel", "stop", "nevermind", "skip"}

    pending_type = pending.get("type")

    if pending_type == "clarification":
        # User answered a clarification; now re-route with their answer
        enriched_entities = {**pending.get("entities", {}), "clarification_answer": user_message}
        return _route_to_agent(
            pending["agent"],
            pending["action"],
            enriched_entities,
            user_message,
            chat_id,
            None,
            "",
        )

    if pending_type == "confirm_schedule":
        if any(w in msg_lower for w in confirm_words):
            return _route_to_agent(
                "scheduler", "create", pending.get("entities", {}), "", chat_id, None, ""
            )
        elif any(w in msg_lower for w in deny_words):
            return "No problem, cancelled. 👍"

    return None


def _record_turn(context: dict, user_msg: str, bot_msg: str):
    """Append this turn to the conversation history."""
    context.setdefault("history", []).append({
        "user": user_msg[:200],
        "bot": bot_msg[:300],
        "timestamp": datetime.now().isoformat(),
    })
