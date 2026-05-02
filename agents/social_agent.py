import logging
from datetime import datetime
from config import PEOPLE_FILE
from storage.json_store import read_data, write_data
from services.llm_service import ask_llm_json, ask_llm

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("add", "met", "save", "remember"):
        return _add_person(entities, user_message)
    elif action in ("find", "who", "search", "recall"):
        return _find_person(entities)
    elif action in ("list", "show", "people"):
        return _list_people()
    elif action in ("note", "update", "context"):
        return _add_note(entities, user_message)
    else:
        return _find_person(entities) if entities.get("name") else _list_people()


def _add_person(entities: dict, user_message: str) -> str:
    """Add a person to social memory."""
    people = read_data(PEOPLE_FILE)
    if not isinstance(people, dict):
        people = {}

    extracted = ask_llm_json(
        f"""Extract person info from: "{user_message}"
JSON: {{"name": "...", "role": "classmate|professor|colleague|friend|other", "context": "where/how you met", "notes": "any extra info"}}""",
        system="Extract person info. JSON only.",
    )

    name = (extracted or {}).get("name") or entities.get("name") or ""
    if not name:
        return "Who did you meet? Tell me their name and where you met them."

    key = name.lower().replace(" ", "_")
    existing = people.get(key, {})

    person = {
        "name": name,
        "role": (extracted or {}).get("role") or entities.get("role") or "other",
        "context": (extracted or {}).get("context") or entities.get("context") or "",
        "notes": (extracted or {}).get("notes") or "",
        "first_met": existing.get("first_met") or datetime.now().isoformat(),
        "last_updated": datetime.now().isoformat(),
        "interactions": existing.get("interactions", 0) + 1,
    }

    people[key] = person
    write_data(PEOPLE_FILE, people)
    return f"👤 Saved: *{name}* ({person['role']}) — {person['context']}"


def _find_person(entities: dict) -> str:
    """Look up a person by name."""
    people = read_data(PEOPLE_FILE)
    if not isinstance(people, dict) or not people:
        return "No people in memory yet. Tell me about someone you met!"

    query = (entities.get("name") or entities.get("who") or "").lower()
    if not query:
        return "Who are you looking for?"

    matches = {k: v for k, v in people.items() if query in k or query in v.get("name", "").lower()}
    if not matches:
        return f"I don't have anyone named '{query}' in memory."

    lines = []
    for person in matches.values():
        lines.append(
            f"👤 *{person['name']}* — {person['role']}\n"
            f"📍 {person['context']}\n"
            f"📝 {person.get('notes', '—')}"
        )
    return "\n\n".join(lines)


def _list_people() -> str:
    """List all people in social memory."""
    people = read_data(PEOPLE_FILE)
    if not isinstance(people, dict) or not people:
        return "Social memory is empty. Tell me about people you meet!"

    lines = [f"👥 *People in memory ({len(people)}):*"]
    for person in list(people.values())[:10]:
        lines.append(f"• *{person['name']}* — {person['role']} | {person['context'][:50]}")
    return "\n".join(lines)


def _add_note(entities: dict, user_message: str) -> str:
    """Add a note to an existing person."""
    people = read_data(PEOPLE_FILE)
    if not isinstance(people, dict):
        return "No people saved yet."

    name = (entities.get("name") or "").lower().replace(" ", "_")
    if not name or name not in people:
        return "Who do you want to add a note for?"

    note = entities.get("note") or user_message
    people[name]["notes"] = (people[name].get("notes") or "") + f"\n{datetime.now().date()}: {note}"
    people[name]["last_updated"] = datetime.now().isoformat()
    write_data(PEOPLE_FILE, people)
    return f"📝 Note added for *{people[name]['name']}*."
