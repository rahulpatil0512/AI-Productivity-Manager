import logging
from datetime import datetime
from services.llm_service import ask_llm
from agents.expense_agent import get_expenses_for_analysis

logger = logging.getLogger(__name__)

BUDGET_LIMITS = {
    "food": 200,
    "transport": 80,
    "entertainment": 60,
    "grocery": 150,
    "health": 50,
    "study": 100,
    "other": 100,
}


def handle(action: str, entities: dict, user_message: str) -> str:
    action = action.lower()

    if action in ("insight", "analyze", "analysis", "report"):
        return _analyze()
    elif action in ("budget", "limit", "overspend"):
        return _budget_check()
    elif action in ("advice", "tips", "save"):
        return _saving_tips()
    else:
        return _analyze()


def _analyze() -> str:
    """Full finance analysis."""
    expenses = get_expenses_for_analysis()
    if not expenses:
        return "No expense data yet. Start logging your spending first."

    now = datetime.now()
    month_expenses = [
        e for e in expenses
        if e.get("date", "").startswith(now.strftime("%Y-%m"))
    ] or expenses[-20:]

    total = sum(e.get("amount", 0) for e in month_expenses)
    by_category: dict = {}
    for e in month_expenses:
        cat = e.get("category", "other")
        by_category[cat] = by_category.get(cat, 0) + e.get("amount", 0)

    top_cat = max(by_category, key=by_category.get) if by_category else "unknown"

    summary_text = "\n".join([f"{k}: €{v:.2f}" for k, v in by_category.items()])
    prompt = f"""Student expense data for {now.strftime('%B')}:
Total spent: €{total:.2f}
Breakdown: {summary_text}

Give 3 short, actionable finance insights. Be direct, no fluff. Max 80 words."""

    insights = ask_llm(
        prompt,
        system="You are a practical student finance advisor. Be concise and helpful.",
        max_tokens=300,
    )

    return (
        f"📈 *Finance Insights — {now.strftime('%B %Y')}*\n"
        f"Total: €{total:.2f} | Top category: {top_cat}\n\n"
        f"{insights}"
    )


def _budget_check() -> str:
    """Check if user is over budget in any category."""
    expenses = get_expenses_for_analysis()
    if not expenses:
        return "No expenses to check."

    now = datetime.now()
    month_expenses = [
        e for e in expenses
        if e.get("date", "").startswith(now.strftime("%Y-%m"))
    ]

    by_category: dict = {}
    for e in month_expenses:
        cat = e.get("category", "other")
        by_category[cat] = by_category.get(cat, 0) + e.get("amount", 0)

    lines = ["💳 *Budget Check:*"]
    all_ok = True
    for cat, limit in BUDGET_LIMITS.items():
        spent = by_category.get(cat, 0)
        pct = round((spent / limit) * 100)
        status = "🔴 OVER" if spent > limit else ("🟡 High" if pct > 80 else "🟢 OK")
        if spent > limit:
            all_ok = False
        lines.append(f"{cat:<15} €{spent:>6.2f} / €{limit} {status}")

    if all_ok:
        lines.append("\n✅ You're within budget across all categories!")
    return "\n".join(lines)


def _saving_tips() -> str:
    """Generate personalized saving tips."""
    expenses = get_expenses_for_analysis()
    recent = expenses[-15:] if expenses else []

    categories = [e.get("category") for e in recent]
    top = max(set(categories), key=categories.count) if categories else "general"

    prompt = f"""A student spends most on: {top}. Give 3 brief, practical tips to save money. 
Be specific and actionable. Max 80 words."""

    tips = ask_llm(prompt, system="Student finance advisor. Short, practical tips only.", max_tokens=200)
    return f"💡 *Money-saving tips:*\n\n{tips}"
