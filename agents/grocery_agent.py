import logging
from services.llm_service import ask_llm
from agents.expense_agent import get_expenses_for_analysis

logger = logging.getLogger(__name__)


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("list", "generate", "suggest", "what"):
        return _generate_list(entities)
    elif action in ("recurring", "history", "usual"):
        return _recurring_items()
    else:
        return _generate_list(entities)


def _generate_list(entities: dict) -> str:
    """Generate a grocery list based on spending history."""
    expenses = get_expenses_for_analysis()
    grocery_expenses = [
        e for e in expenses
        if e.get("category") in ("grocery", "food")
    ]

    all_items = []
    for e in grocery_expenses[-10:]:
        all_items.extend(e.get("items", []))

    # Use LLM to generate smart list
    context = f"Past items bought: {', '.join(all_items[:30])}" if all_items else "No history yet"
    num_days = entities.get("days", 7)

    prompt = f"""Generate a practical grocery list for a student for {num_days} days.
{context}
Include basics + anything recurring. Group by: Produce, Dairy, Grains, Protein, Other.
Keep it concise — max 20 items total."""

    result = ask_llm(
        prompt,
        system="You help students shop efficiently. Be practical and brief.",
        max_tokens=400,
    )
    return f"🛒 *Grocery List ({num_days} days):*\n\n{result}"


def _recurring_items() -> str:
    """Show items the user buys repeatedly."""
    expenses = get_expenses_for_analysis()
    all_items = []
    for e in expenses:
        if e.get("category") in ("grocery", "food"):
            all_items.extend([i.lower() for i in e.get("items", [])])

    if not all_items:
        return "No grocery history yet. Log your grocery receipts to see patterns."

    # Count frequencies
    freq: dict = {}
    for item in all_items:
        freq[item] = freq.get(item, 0) + 1

    top_items = sorted(freq.items(), key=lambda x: -x[1])[:10]
    lines = ["🔁 *Your regular items:*"]
    for item, count in top_items:
        lines.append(f"• {item} (×{count})")
    return "\n".join(lines)
