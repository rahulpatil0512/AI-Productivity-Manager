import logging
from datetime import datetime
from config import EXPENSES_FILE
from storage.json_store import read_data, write_data
from services.llm_service import ask_llm_json

logger = logging.getLogger(__name__)

CATEGORIES = ["food", "transport", "study", "entertainment", "health", "grocery", "other"]


def handle(action: str, entities: dict, user_message: str, image_text: str = None) -> str:
    action = action.lower()

    if action in ("add", "log", "record", "spent", "bought"):
        return _add_expense(entities, user_message, image_text)
    elif action in ("list", "show", "history", "view"):
        return _list_expenses(entities)
    elif action in ("summary", "total", "report"):
        return _summary(entities)
    else:
        return _add_expense(entities, user_message, image_text)


def _add_expense(entities: dict, user_message: str, image_text: str = None) -> str:
    """Add a new expense, optionally parsing from OCR text."""
    expenses = read_data(EXPENSES_FILE)
    if not isinstance(expenses, list):
        expenses = []

    source_text = image_text or user_message

    extracted = ask_llm_json(
        f"""Extract expense details from this text:

"{source_text}"

JSON response:
{{
  "amount": 12.50,
  "currency": "EUR",
  "store": "name of store or merchant",
  "category": "food|transport|study|entertainment|health|grocery|other",
  "items": ["item1", "item2"],
  "description": "short summary"
}}

If amount is not mentioned, return null for amount.""",
        system="Extract expense/purchase info from text. JSON only.",
    )

    if not extracted or extracted.get("amount") is None:
        # Try entity fallback
        amount = entities.get("amount")
        if not amount:
            return "How much did you spend, and on what? (e.g. '€15 on lunch at McDonald's')"
        extracted = {
            "amount": float(amount),
            "currency": entities.get("currency", "EUR"),
            "store": entities.get("store") or entities.get("at") or "Unknown",
            "category": entities.get("category", "other"),
            "items": [],
            "description": user_message[:100],
        }

    expense = {
        "id": f"exp_{int(datetime.now().timestamp())}",
        "amount": float(extracted.get("amount", 0)),
        "currency": extracted.get("currency", "EUR"),
        "store": extracted.get("store", "Unknown"),
        "category": extracted.get("category", "other"),
        "items": extracted.get("items", []),
        "description": extracted.get("description", ""),
        "date": datetime.now().date().isoformat(),
        "created_at": datetime.now().isoformat(),
        "from_image": image_text is not None,
    }

    expenses.append(expense)
    write_data(EXPENSES_FILE, expenses)

    items_str = ", ".join(expense["items"][:3]) if expense["items"] else expense["description"]
    return (
        f"💸 Logged: *{expense['currency']} {expense['amount']:.2f}* at {expense['store']}\n"
        f"📂 Category: {expense['category']}"
        + (f"\n🛒 {items_str}" if items_str else "")
    )


def _list_expenses(entities: dict) -> str:
    """List recent expenses."""
    expenses = read_data(EXPENSES_FILE)
    if not isinstance(expenses, list) or not expenses:
        return "No expenses logged yet."

    # Get last 7 expenses
    recent = expenses[-7:]
    lines = ["💰 *Recent expenses:*"]
    for e in reversed(recent):
        lines.append(
            f"• {e.get('currency', 'EUR')} {e.get('amount', 0):.2f} — {e.get('store', '?')} [{e.get('category', '?')}]"
        )
    return "\n".join(lines)


def _summary(entities: dict) -> str:
    """Provide a spending summary."""
    expenses = read_data(EXPENSES_FILE)
    if not isinstance(expenses, list) or not expenses:
        return "No expenses to summarize."

    # Default: current month
    now = datetime.now()
    month_expenses = [
        e for e in expenses
        if e.get("date", "").startswith(now.strftime("%Y-%m"))
    ]

    if not month_expenses:
        month_expenses = expenses[-20:]

    total = sum(e.get("amount", 0) for e in month_expenses)
    by_category: dict = {}
    for e in month_expenses:
        cat = e.get("category", "other")
        by_category[cat] = by_category.get(cat, 0) + e.get("amount", 0)

    lines = [f"📊 *Spending Summary ({now.strftime('%B %Y')})*", f"💶 Total: €{total:.2f}\n"]
    for cat, amt in sorted(by_category.items(), key=lambda x: -x[1]):
        pct = round((amt / total) * 100) if total else 0
        bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
        lines.append(f"{cat:<15} €{amt:>6.2f}  {bar} {pct}%")

    return "\n".join(lines)


def get_expenses_for_analysis() -> list[dict]:
    """Public helper: return all expenses."""
    data = read_data(EXPENSES_FILE)
    return data if isinstance(data, list) else []
