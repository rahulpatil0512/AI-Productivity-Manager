import anthropic
import json
import logging
from typing import Optional
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL

logger = logging.getLogger(__name__)
client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def ask_llm(
    prompt: str,
    system: str = "You are a helpful AI personal assistant for students.",
    max_tokens: int = 1024,
    temperature: float = 0.3,
) -> str:
    """Send a prompt to Claude and return the text response."""
    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text.strip()
    except Exception as e:
        logger.error(f"LLM error: {e}")
        return "I ran into an issue processing that. Please try again."


def ask_llm_json(
    prompt: str,
    system: str = "You are a helpful AI assistant. Always respond with valid JSON only, no markdown.",
    max_tokens: int = 1024,
) -> Optional[dict]:
    """Ask LLM for a JSON-structured response. Returns parsed dict or None on failure."""
    raw = ask_llm(prompt, system=system, max_tokens=max_tokens)
    # Strip markdown code fences if present
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.warning(f"LLM returned non-JSON: {raw[:200]}")
        return None


def classify_intent(user_message: str, context: str = "") -> dict:
    """
    Classify user intent into a structured routing decision.
    Returns dict with keys: agent, action, entities, clarification_needed
    """
    system = """You are an intent classifier for a student life assistant.
Respond ONLY with a valid JSON object, no markdown, no explanation.

Available agents: orchestrator, scheduler, task, career, resume, expense, finance, grocery, social, communication, activity, weekly_planner, productivity, learning

Respond with this exact structure:
{
  "agent": "<primary agent name>",
  "secondary_agents": [],
  "action": "<verb describing what to do>",
  "entities": {},
  "clarification_needed": false,
  "clarification_question": ""
}"""

    prompt = f"""Previous context: {context}

User message: "{user_message}"

Classify the intent."""

    result = ask_llm_json(prompt, system=system, max_tokens=512)
    if not result:
        return {
            "agent": "communication",
            "secondary_agents": [],
            "action": "respond",
            "entities": {},
            "clarification_needed": False,
            "clarification_question": "",
        }
    return result
