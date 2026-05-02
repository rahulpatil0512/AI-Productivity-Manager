import logging
from services.llm_service import ask_llm

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str, context: str = "") -> str:
    """Generate a natural, concise response to a general message."""

    system = """You are a smart AI assistant for a student. Be:
- Direct and concise (max 3 sentences usually)  
- Friendly but not over-enthusiastic
- Helpful, practical
- Natural (not robotic or verbose)
Never use filler phrases like 'Certainly!' or 'Great question!'"""

    prompt = f"""Context: {context}

User: {user_message}

Reply naturally and helpfully."""

    return ask_llm(prompt, system=system, max_tokens=300)


def generate_reply(context: str, user_message: str) -> str:
    """Alias for orchestrator use."""
    return handle("respond", {}, user_message, context=context)
