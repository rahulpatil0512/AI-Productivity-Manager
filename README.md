# AI Personal Life OS

A Telegram bot backed by 13 specialized AI agents that manages a student's schedule, tasks, expenses, job search, and weekly planning — through plain conversation, not slash commands.

```
You: I spent €12 at Lidl on groceries
Bot: 💸 Logged: EUR 12.00 at Lidl · 📂 Category: grocery

You: Find me backend internships
Bot: 🔍 Software Engineering Intern — TechCorp GmbH · 📍 Berlin (Hybrid) · 🎯 Match: 80%

You: I met Professor Weber at the AI seminar — he's my thesis supervisor
Bot: 👤 Saved: Professor Weber (professor) — met at AI seminar
```

## Why 13 agents instead of one prompt

A single "do everything" LLM prompt gets unreliable fast once it has to schedule events, parse receipts, track a job search, and remember people — each of those needs different tools, different state, and different failure handling. This system routes every message through a Claude-backed orchestrator that classifies intent and maintains conversational context, then hands off to a narrow, testable agent for that one job. The result: schedule conflict detection, receipt OCR, resume-to-job matching, and social memory can all evolve independently without one becoming a monolith that breaks the others.

## Architecture

```
Telegram message ──▶ FastAPI /webhook ──▶ Orchestrator (Claude: intent + context)
                                                  │
                        ┌─────────────────────────┼─────────────────────────┐
                        ▼                          ▼                          ▼
                Scheduler / Task            Career / Resume /          Social / Activity /
                (conflict detection,         Expense / Finance          Weekly Planner /
                 free-slot finding)          (OCR on receipts)          Productivity / Learning
                        │                          │                          │
                        └──────────────────────────┴──────────────────────────┘
                                                  ▼
                                        JSON storage (data/)
                                                  ▼
                                     Response → Telegram (+ background
                                              reminder loop)
```

## The 13 agents

| Agent | What it handles |
|---|---|
| `orchestrator` | Intent parsing, routing, short-term memory, multi-step tasks |
| `scheduler_agent` | Create/list/delete events, conflict detection, free-slot finding |
| `task_agent` | Add tasks, set reminders, prioritize, mark done |
| `career_agent` | Job search with resume skill-matching, application tracking |
| `resume_agent` | Parses resume text → extracts skills, experience, projects |
| `expense_agent` | Logs expenses manually or from a receipt photo (OCR) |
| `finance_agent` | Monthly spending insights, budget checks, saving tips |
| `grocery_agent` | Generates grocery lists from spending history |
| `social_agent` | Remembers people you meet and looks them up later |
| `communication_agent` | General conversation, natural replies |
| `activity_agent` | Suggests activities based on free time and mood |
| `weekly_planner_agent` | Generates structured weekly study/work plans |
| `productivity_agent` | Productivity status, Pomodoro focus mode, next-task suggestion |
| `learning_agent` | Tracks usage patterns to personalize recommendations |

## Tech stack

`Python` · `FastAPI` · Claude (Anthropic) · `python-telegram-bot` · `pytesseract` (receipt OCR) · `httpx` (async) · JSON file storage · `ngrok` (local tunneling)

## Quick start

```bash
git clone <this-repo> && cd ai-life-os
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Telegram bot token (via @BotFather) + Anthropic API key

ngrok http 8000                      # terminal 1: public tunnel
python main.py                       # terminal 2: server
```

Message your bot on Telegram and it's live. Run the full test suite without any API keys or Docker: `python test_local.py` (26/26 tests, all LLM/Telegram calls mocked).

<details>
<summary><b>Full setup guide</b> (getting tokens, running with two terminals, troubleshooting)</summary>

**Getting your tokens**
- **Telegram Bot Token** — message [@BotFather](https://t.me/BotFather) on Telegram, `/newbot`, follow the prompts.
- **Anthropic API Key** — [console.anthropic.com](https://console.anthropic.com) → API Keys → Create Key.
- **Webhook URL** — `ngrok http 8000`, then copy the `https://xxxx.ngrok-free.app` URL into `TELEGRAM_WEBHOOK_URL`.
- **(Optional) Tesseract OCR** for receipt scanning — `brew install tesseract` (Mac) or `sudo apt install tesseract-ocr` (Ubuntu).

**Running:** two terminals — one for `ngrok http 8000`, one for `python main.py` (after activating the venv).

**Troubleshooting**
| Symptom | Fix |
|---|---|
| Bot doesn't respond | Check `TELEGRAM_BOT_TOKEN` is correct and ngrok is running |
| Webhook registration failed | `TELEGRAM_WEBHOOK_URL` must be the *current* ngrok HTTPS URL, no trailing slash |
| `AuthenticationError` from Claude | Check `ANTHROPIC_API_KEY` and that billing is set up |
| ngrok URL changed | Restart ngrok → update `.env` → restart `python main.py` (ngrok URLs rotate on the free tier) |
| OCR not working | Install Tesseract (see above) |

</details>

## Example conversations

<details>
<summary>Scheduling, tasks, expenses, career, and weekly planning</summary>

**Scheduling with conflict detection**
```
You: Schedule a study session tomorrow at 3 PM for 90 minutes
Bot: ✅ Scheduled Study session — tomorrow at 3:00 PM (1h 30m)

You: Schedule a call tomorrow at 3:30 PM
Bot: ⚠️ Conflict: Overlaps with Study session. 💡 Try 4:45 PM instead?
```

**Tasks & reminders**
```
You: Remind me to submit my project report Friday at 11 PM
Bot: ✅ Task saved: Submit project report ⏰ Friday at 11:00 PM
```

**Expenses, including receipt photos**
```
You: [sends a photo of a receipt]
Bot: 💸 Logged: EUR 23.40 at Rewe · 🛒 yoghurt, pasta, chicken, olive oil
```

**Career**
```
You: Resume: Jane Doe | Python, FastAPI, SQL, Docker | Backend Dev Intern at SAP
Bot: ✅ Resume saved — 🛠 Skills: Python, FastAPI, SQL, Docker

You: I applied to TechCorp today
Bot: 📝 Tracked application to TechCorp. Good luck! 🤞
```

**Weekly planning**
```
You: Plan my week
Bot: 📅 Week of May 03 — Monday: Study 9–11am | Job search 2–3pm | Exercise 6pm ...
```

</details>

## Roadmap

Google Calendar sync, Google Sheets expense export, Whisper voice transcription, multi-user support, a PostgreSQL backend, a read-only web dashboard, n8n workflow triggers.

## License

MIT
