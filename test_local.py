"""
test_local.py — Local integration test for AI Personal Life OS
Run with: python test_local.py

Tests all core flows by mocking LLM calls. No API keys required.
"""
import sys, os, asyncio, json
sys.path.insert(0, os.path.dirname(__file__))

# ── Setup: patch LLM before any agent imports ─────────────────────────────
import services.llm_service as llm_svc

INTENT_RESPONSES = {
    "schedule":      {"agent": "scheduler",      "secondary_agents": [], "action": "create",   "entities": {"title": "Study session", "datetime": "tomorrow at 3 PM", "duration_minutes": 90}, "clarification_needed": False, "clarification_question": ""},
    "task":          {"agent": "task",           "secondary_agents": [], "action": "add",      "entities": {"title": "Submit assignment", "datetime": "tomorrow at 9 PM", "category": "study", "priority": "high"}, "clarification_needed": False, "clarification_question": ""},
    "task_list":     {"agent": "task",           "secondary_agents": [], "action": "list",     "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "expense":       {"agent": "expense",        "secondary_agents": [], "action": "add",      "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "expense_sum":   {"agent": "expense",        "secondary_agents": [], "action": "summary",  "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "career":        {"agent": "career",         "secondary_agents": [], "action": "search",   "entities": {"type": "internship"}, "clarification_needed": False, "clarification_question": ""},
    "weekly":        {"agent": "weekly_planner", "secondary_agents": [], "action": "generate", "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "social":        {"agent": "social",         "secondary_agents": [], "action": "add",      "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "finance":       {"agent": "finance",        "secondary_agents": [], "action": "analyze",  "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "grocery":       {"agent": "grocery",        "secondary_agents": [], "action": "generate", "entities": {"days": 7}, "clarification_needed": False, "clarification_question": ""},
    "productivity":  {"agent": "productivity",   "secondary_agents": [], "action": "check",    "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "activity":      {"agent": "activity",       "secondary_agents": [], "action": "suggest",  "entities": {"duration_minutes": 60}, "clarification_needed": False, "clarification_question": ""},
    "resume":        {"agent": "resume",         "secondary_agents": [], "action": "add",      "entities": {}, "clarification_needed": False, "clarification_question": ""},
    "learning":      {"agent": "learning",       "secondary_agents": [], "action": "patterns", "entities": {}, "clarification_needed": False, "clarification_question": ""},
}

_intent_key_queue = []  # filled per test

def mock_classify_intent(msg, context=""):
    key = _intent_key_queue.pop(0) if _intent_key_queue else "task"
    return INTENT_RESPONSES[key]

def mock_ask_json(*a, **kw):
    prompt = a[0] if a else ""
    # Expense extraction
    if "expense" in prompt.lower() or "amount" in prompt.lower():
        return {"amount": 8.50, "currency": "EUR", "store": "Edeka", "category": "grocery", "items": ["milk", "bread"], "description": "grocery shopping"}
    # Task extraction
    if "task" in prompt.lower() or "remind" in prompt.lower():
        return {"title": "Submit assignment", "datetime": "tomorrow at 9 PM", "category": "study", "priority": "high"}
    # Schedule extraction
    if "event" in prompt.lower() or "schedule" in prompt.lower() or "calendar" in prompt.lower():
        return {"title": "Study session", "datetime": "tomorrow at 3 PM", "duration_minutes": 90}
    # Resume extraction
    if "resume" in prompt.lower() or "skills" in prompt.lower():
        return {"name": "Test Student", "email": "student@uni.de", "skills": ["Python", "FastAPI", "SQL", "Docker"], "experience": [{"role": "Intern", "company": "TechCo", "duration": "6 months"}], "projects": [{"name": "AI Assistant", "description": "Built LLM app", "tech": ["Python"]}], "education": [{"degree": "BSc CS", "institution": "Uni Stuttgart", "year": "2025"}]}
    # Social / person extraction
    if "person" in prompt.lower() or "name" in prompt.lower() or "met" in prompt.lower():
        return {"name": "Maria Müller", "role": "classmate", "context": "met at Python workshop", "notes": "works on ML thesis"}
    return None

def mock_ask_llm(*a, **kw):
    return "✅ This is a mocked LLM response for testing purposes."

llm_svc.classify_intent = mock_classify_intent
llm_svc.ask_llm_json = mock_ask_json
llm_svc.ask_llm = mock_ask_llm

# Patch classify_intent inside orchestrator's already-imported binding
import agents.orchestrator as orch_mod
orch_mod.classify_intent = mock_classify_intent

# ── Test runner ───────────────────────────────────────────────────────────────
CHAT_ID = 12345
PASS = 0
FAIL = 0

def section(name):
    print(f"\n{'='*60}")
    print(f"  {name}")
    print(f"{'='*60}")

def check(test_name: str, result: str, must_contain: list[str] = None, must_not_be_empty=True):
    global PASS, FAIL
    ok = True
    if must_not_be_empty and not result:
        print(f"  ❌ {test_name}: EMPTY RESPONSE")
        FAIL += 1
        return
    if must_contain:
        for needle in must_contain:
            if needle.lower() not in result.lower():
                print(f"  ❌ {test_name}: missing '{needle}' in: {result[:80]}")
                ok = False
                break
    if ok:
        short = result.replace("\n", " ")[:80]
        print(f"  ✅ {test_name}: {short}")
        PASS += 1
    else:
        FAIL += 1

async def run_tests():
    from agents.orchestrator import process_message
    from storage.json_store import write_data
    import config

    # Reset data for clean test run
    write_data(config.TASKS_FILE, [])
    write_data(config.SCHEDULE_FILE, [])
    write_data(config.EXPENSES_FILE, [])
    write_data(config.PEOPLE_FILE, {})
    write_data(config.RESUMES_FILE, [])

    # ─────────────────────────────────────────────────────────────
    section("1. TASK REMINDER FLOW")
    # ─────────────────────────────────────────────────────────────
    _intent_key_queue.append("task")
    result = await process_message(CHAT_ID, "Remind me to submit my assignment tomorrow at 9 PM")
    check("Add task with reminder", result, ["Submit assignment", "remind"])

    _intent_key_queue.append("task_list")
    result = await process_message(CHAT_ID, "Show my tasks")
    check("List tasks", result, ["task", "Submit"])

    # Mark done
    from agents import task_agent
    result = task_agent.handle("done", {"title": "Submit"}, "mark submit done")
    check("Mark task done", result, ["done", "Submit"])

    # ─────────────────────────────────────────────────────────────
    section("2. SCHEDULING FLOW")
    # ─────────────────────────────────────────────────────────────
    _intent_key_queue.append("schedule")
    result = await process_message(CHAT_ID, "Schedule a study session tomorrow at 3 PM for 90 minutes")
    check("Schedule event", result, ["Study session", "tomorrow"])

    # List schedule
    from agents import scheduler_agent
    from datetime import datetime, timedelta
    result = scheduler_agent.handle("list", {"datetime": "tomorrow"}, "show tomorrow")
    check("List schedule", result, ["3:00 PM", "Study session"])

    # Free slot finder
    from datetime import date
    result = scheduler_agent._find_availability({"datetime": "tomorrow", "duration_minutes": 60})
    check("Find free slots", result, ["Free slots"])

    # Conflict check
    result = scheduler_agent.handle("create", {"title": "Conflict test", "datetime": "tomorrow at 3 PM", "duration_minutes": 30}, "schedule at 3pm tomorrow")
    check("Conflict detection", result, ["Conflict", "Overlaps"])

    # ─────────────────────────────────────────────────────────────
    section("3. EXPENSE TRACKING FLOW")
    # ─────────────────────────────────────────────────────────────
    _intent_key_queue.append("expense")
    result = await process_message(CHAT_ID, "I spent €8.50 at Edeka on milk and bread")
    check("Log expense", result, ["8.50", "Edeka"])

    _intent_key_queue.append("expense_sum")
    result = await process_message(CHAT_ID, "Show my spending summary")
    check("Expense summary", result, ["Total", "grocery"])

    # Budget check
    from agents import finance_agent
    result = finance_agent.handle("budget", {}, "check budget")
    check("Budget check", result, ["Budget Check", "grocery"])

    # ─────────────────────────────────────────────────────────────
    section("4. CAREER & RESUME FLOW")
    # ─────────────────────────────────────────────────────────────
    # Parse resume
    from agents import resume_agent
    sample = "John Doe | Python, FastAPI, SQL | Intern at TechCo | BSc CS Stuttgart"
    result = resume_agent.handle("add", {}, sample)
    check("Parse resume", result, ["saved", "skills"])

    # Job search with skill matching
    _intent_key_queue.append("career")
    result = await process_message(CHAT_ID, "Find me internships in backend development")
    check("Job search", result, ["match", "intern"])

    # Track application
    from agents import career_agent
    result = career_agent.handle("apply", {"company": "TechCorp GmbH"}, "apply to TechCorp GmbH")
    check("Track application", result, ["TechCorp"])

    result = career_agent.handle("applications", {}, "show applications")
    check("List applications", result, ["TechCorp", "applied"])

    # ─────────────────────────────────────────────────────────────
    section("5. SOCIAL MEMORY FLOW")
    # ─────────────────────────────────────────────────────────────
    _intent_key_queue.append("social")
    result = await process_message(CHAT_ID, "I met Maria Müller today at the Python workshop")
    check("Add person", result, ["Maria"])

    from agents import social_agent
    result = social_agent.handle("find", {"name": "maria"}, "who is maria")
    check("Find person", result, ["Maria", "classmate"])

    result = social_agent.handle("list", {}, "show people")
    check("List people", result, ["Maria"])

    # ─────────────────────────────────────────────────────────────
    section("6. WEEKLY PLANNER")
    # ─────────────────────────────────────────────────────────────
    _intent_key_queue.append("weekly")
    result = await process_message(CHAT_ID, "Plan my week")
    check("Weekly plan", result, ["Plan", "Week"])

    # ─────────────────────────────────────────────────────────────
    section("7. PRODUCTIVITY FLOW")
    # ─────────────────────────────────────────────────────────────
    _intent_key_queue.append("productivity")
    result = await process_message(CHAT_ID, "How is my productivity looking?")
    check("Productivity check", result, ["Productivity"])

    # ─────────────────────────────────────────────────────────────
    section("8. GROCERY & FINANCE")
    # ─────────────────────────────────────────────────────────────
    _intent_key_queue.append("grocery")
    result = await process_message(CHAT_ID, "Generate my grocery list for this week")
    check("Grocery list", result, ["Grocery List"])

    _intent_key_queue.append("finance")
    result = await process_message(CHAT_ID, "Give me finance insights")
    check("Finance insights", result, ["Finance", "grocery"])

    # ─────────────────────────────────────────────────────────────
    section("9. LEARNING AGENT")
    # ─────────────────────────────────────────────────────────────
    from agents import learning_agent
    for _ in range(6):
        learning_agent.record_interaction("schedule", "scheduler")
    result = learning_agent.handle("patterns", {}, "show patterns")
    check("Learning patterns", result, ["scheduler"])

    # ─────────────────────────────────────────────────────────────
    section("10. OCR SERVICE (no tesseract required)")
    # ─────────────────────────────────────────────────────────────
    from services.ocr_service import extract_text_from_image
    result = extract_text_from_image(b"fake-image-bytes")
    # OCR may return None without tesseract — that's OK, it's graceful
    check("OCR graceful fail", result if result else "graceful None returned", [])

    # ─────────────────────────────────────────────────────────────
    section("11. CONFLICT CHECKER")
    # ─────────────────────────────────────────────────────────────
    from core.conflict_checker import check_conflicts
    from datetime import datetime, timedelta
    schedule = [{"start": datetime.now().replace(hour=15, minute=0).isoformat(),
                 "end": datetime.now().replace(hour=16, minute=0).isoformat(), "title": "Lecture"}]
    r = check_conflicts(schedule, datetime.now().replace(hour=15, minute=30),
                        datetime.now().replace(hour=16, minute=30))
    check("Conflict hard detection", r["reason"], ["Lecture"])
    r2 = check_conflicts(schedule, datetime.now().replace(hour=17, minute=0),
                         datetime.now().replace(hour=18, minute=0))
    assert not r2["has_conflict"], "Should not conflict"
    print("  ✅ Conflict clear-path: no false positives")
    global PASS
    PASS += 1

    # ─────────────────────────────────────────────────────────────
    section("12. CONTEXT PERSISTENCE")
    # ─────────────────────────────────────────────────────────────
    from agents.orchestrator import _load_context, _save_context, _record_turn
    ctx = _load_context(CHAT_ID)
    _record_turn(ctx, "test message", "test response")
    _save_context(CHAT_ID, ctx)
    ctx2 = _load_context(CHAT_ID)
    assert len(ctx2["history"]) > 0, "Context not persisted"
    check("Context persistence", ctx2["history"][-1]["user"], ["test message"])

    # ─────────────────────────────────────────────────────────────
    section("RESULTS")
    # ─────────────────────────────────────────────────────────────
    total = PASS + FAIL
    pct = round((PASS / total) * 100) if total else 0
    print(f"\n  Passed: {PASS}/{total} ({pct}%)")
    if FAIL:
        print(f"  Failed: {FAIL}")
        return False
    print("  🎉 All tests passed!")
    return True

if __name__ == "__main__":
    success = asyncio.run(run_tests())
    sys.exit(0 if success else 1)
