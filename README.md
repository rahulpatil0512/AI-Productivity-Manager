# 🤖 AI Personal Life OS for Students

> A production-quality, modular multi-agent AI system that runs as your personal Telegram assistant — managing your schedule, tasks, job search, expenses, social life, and productivity in one place.

Built with **Python · FastAPI · Claude API (Anthropic) · Telegram Bot API**

---

## 📸 What It Does

Send a message to your Telegram bot. The system understands what you mean, routes it to the right agent, and replies like a real assistant — not a chatbot.

```
You:  "Remind me to submit my thesis draft tomorrow at 9 PM"
Bot:  ✅ Task saved: Submit thesis draft
      ⏰ I'll remind you tomorrow at 9:00 PM

You:  "I spent €12 at Lidl on groceries"
Bot:  💸 Logged: EUR 12.00 at Lidl
      📂 Category: grocery

You:  "Find me backend internships"
Bot:  🔍 Top job matches for you:
      Software Engineering Intern — TechCorp GmbH
      📍 Berlin (Hybrid) | 🎯 Match: ████░ 80%
```

---

## 🏗️ Architecture

```
Telegram Message
      ↓
FastAPI Webhook  (/webhook)
      ↓
Orchestrator  ←→  LLM (Claude) — intent classification + context
      ↓
┌─────────────────────────────────────────────────┐
│  Agent Layer                                     │
│  Scheduler · Task · Career · Resume · Expense   │
│  Finance · Grocery · Social · Activity · More   │
└─────────────────────────────────────────────────┘
      ↓
JSON Storage (data/)
      ↓
Response → Telegram
```

The orchestrator maintains **conversational context per user**, resolves ambiguity, and can call **multiple agents in sequence** for complex requests.

---

## 🧠 Agent System

| Agent | What it handles |
|-------|----------------|
| `orchestrator` | Intent parsing, routing, short-term memory, multi-step tasks |
| `scheduler_agent` | Create/list/delete events, conflict detection, free-slot finding |
| `task_agent` | Add tasks, set reminders, prioritise, mark done |
| `career_agent` | Job search with resume skill-matching, application tracking |
| `resume_agent` | Parse resume text → extract skills, experience, projects |
| `expense_agent` | Log expenses manually or from receipt photo (OCR) |
| `finance_agent` | Monthly spending insights, budget checks, saving tips |
| `grocery_agent` | Generate grocery lists from spending history |
| `social_agent` | Remember people you meet, store context, look them up later |
| `communication_agent` | General conversation, natural replies |
| `activity_agent` | Suggest activities based on free time and mood |
| `weekly_planner_agent` | Generate structured weekly study/work plans |
| `productivity_agent` | Productivity status, Pomodoro focus mode, next-task suggestion |
| `learning_agent` | Track usage patterns, personalise recommendations |

---

## 📁 Project Structure

```
ai_life_os/
│
├── agents/
│   ├── orchestrator.py           # Central brain
│   ├── scheduler_agent.py
│   ├── task_agent.py
│   ├── career_agent.py
│   ├── resume_agent.py
│   ├── expense_agent.py
│   ├── finance_agent.py
│   ├── grocery_agent.py
│   ├── social_agent.py
│   ├── communication_agent.py
│   ├── activity_agent.py
│   ├── weekly_planner_agent.py
│   ├── productivity_agent.py
│   └── learning_agent.py
│
├── core/
│   ├── calendar_engine.py        # Natural language time parsing, free-slot finder
│   ├── conflict_checker.py       # Hard/soft schedule conflict detection
│   └── scheduler_utils.py        # Datetime helpers
│
├── services/
│   ├── llm_service.py            # Claude API wrapper (ask_llm, classify_intent)
│   ├── ocr_service.py            # Tesseract OCR for receipt images
│   ├── telegram_service.py       # Send/receive messages, download files
│   └── notification_service.py   # Background reminder loop
│
├── storage/
│   └── json_store.py             # read_data / write_data / append / update / delete
│
├── data/                         # Auto-created on first run
│   ├── tasks.json
│   ├── schedule.json
│   ├── expenses.json
│   ├── people.json
│   ├── resumes.json
│   ├── context.json
│   └── career_applications.json
│
├── api/
│   └── routes.py                 # /webhook, /health, /test
│
├── main.py                       # App entry point
├── config.py                     # All env vars
├── test_local.py                 # Full test suite — no API keys needed
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚙️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| Web Framework | FastAPI |
| Server | Uvicorn |
| AI / LLM | Claude (Anthropic API) — `claude-sonnet-4-20250514` |
| Bot Interface | Telegram Bot API |
| HTTP Client | httpx (async) |
| OCR | pytesseract + Pillow |
| Storage | JSON files (local) |
| Config | python-dotenv |

---

## 🚀 Setup & Installation

### Prerequisites

- Python 3.11+
- A [Telegram Bot token](https://t.me/BotFather)
- An [Anthropic API key](https://console.anthropic.com)
- A public HTTPS URL ([ngrok](https://ngrok.com) works perfectly for local dev)
- *(Optional)* Tesseract OCR for receipt scanning

---

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-life-os.git
cd ai-life-os
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your values:

```env
TELEGRAM_BOT_TOKEN=7123456789:AAFxxxxxxxxxxxxxxxx
TELEGRAM_WEBHOOK_URL=https://abc123.ngrok-free.app
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxxxxx
CLAUDE_MODEL=claude-sonnet-4-20250514
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=false
```

#### Getting your tokens

**Telegram Bot Token**
1. Open Telegram → search `@BotFather`
2. Send `/newbot` → follow prompts
3. Copy the token BotFather gives you

**Anthropic API Key**
1. Go to [console.anthropic.com](https://console.anthropic.com)
2. API Keys → Create Key
3. Add a payment method (needed for API access)

**Webhook URL via ngrok**
```bash
# Install ngrok from https://ngrok.com/download
ngrok config add-authtoken YOUR_NGROK_TOKEN
ngrok http 8000
# Copy the https://xxxx.ngrok-free.app URL into TELEGRAM_WEBHOOK_URL
```

### 5. (Optional) Install Tesseract for receipt OCR

```bash
# macOS
brew install tesseract

# Ubuntu / Debian
sudo apt install tesseract-ocr

# Windows: https://github.com/UB-Mannheim/tesseract/wiki
```

---

## ▶️ Running the System

You need **two terminals** open simultaneously.

**Terminal 1 — Tunnel:**
```bash
ngrok http 8000
```

**Terminal 2 — Server:**
```bash
source .venv/bin/activate
python main.py
```

Expected startup output:
```
INFO: Starting AI Personal Life OS...
INFO: Telegram webhook registered: https://xxxx.ngrok-free.app/webhook
INFO: Reminder background loop started.
INFO: Startup complete. AI Life OS is ready.
INFO: Uvicorn running on http://0.0.0.0:8000
```

Open your Telegram bot and start sending messages.

---

## 🧪 Running Tests (No API Keys Required)

The test suite mocks all LLM and Telegram calls — you can run it without any credentials:

```bash
python test_local.py
```

Expected output:
```
============================================================
  1. TASK REMINDER FLOW
============================================================
  ✅ Add task with reminder: ✅ Task saved: *Submit assignment*...
  ✅ List tasks: 📋 *Your tasks:*...
  ✅ Mark task done: ✅ Marked done:...

...

============================================================
  RESULTS
============================================================

  Passed: 26/26 (100%)
  🎉 All tests passed!
```

---

## 💬 Example Conversations

### Scheduling
```
You: Schedule a study session tomorrow at 3 PM for 90 minutes
Bot: ✅ Scheduled *Study session*
     📅 tomorrow at 3:00 PM (1h 30m)

You: Schedule a call tomorrow at 3:30 PM
Bot: ⚠️ Conflict: Overlaps with Study session
     💡 Try 4:45 PM
     Want me to use the suggested time instead?

You: What's on my schedule tomorrow?
Bot: 📅 Sunday, May 04
     • 3:00 PM — Study session
```

### Tasks & Reminders
```
You: Remind me to submit my project report Friday at 11 PM
Bot: ✅ Task saved: *Submit project report*
     ⏰ I'll remind you Friday at 11:00 PM

You: Show my tasks
Bot: 📋 Your tasks:
     🔴 Submit project report ⏰ Friday at 11:00 PM

You: Mark project report done
Bot: ✅ Marked done: *Submit project report* — nice work! 💪
```

### Expense Tracking
```
You: I spent €8.50 at Edeka on bread and milk
Bot: 💸 Logged: EUR 8.50 at Edeka
     📂 Category: grocery
     🛒 bread, milk

You: [Send a photo of a receipt]
Bot: 💸 Logged: EUR 23.40 at Rewe
     📂 Category: grocery
     🛒 yoghurt, pasta, chicken, olive oil

You: Expense summary
Bot: 📊 Spending Summary (May 2026)
     💶 Total: €31.90
     grocery   €31.90  ██████████ 100%
```

### Career & Job Search
```
You: Resume: Jane Doe | Python, FastAPI, SQL, Docker | Backend Dev Intern at SAP
Bot: ✅ Resume saved for *Jane Doe*
     🛠 Skills: Python, FastAPI, SQL, Docker
     💼 Experience: 1 role(s) | Projects: 0

You: Find me backend internships
Bot: 🔍 Top job matches for you:
     *Software Engineering Intern* — TechCorp GmbH
     📍 Berlin (Hybrid) | 🎯 Match: ████░ 80%

You: I applied to TechCorp today
Bot: 📝 Tracked application to *TechCorp*. Good luck! 🤞
```

### Social Memory
```
You: I met Professor Weber at the AI seminar — he's my thesis supervisor
Bot: 👤 Saved: *Professor Weber* (professor) — met at AI seminar

You: Who is Professor Weber?
Bot: 👤 *Professor Weber* — professor
     📍 met at AI seminar
```

### Weekly Planning
```
You: Plan my week
Bot: 📅 Week of May 03 — Your Plan:

     Monday: Study 9–11am | Job search 2–3pm | Exercise 6pm
     Tuesday: Deep work block 10am–1pm | Review tasks 4pm
     ...
```


---

## 🔧 Troubleshooting

| Problem | Solution |
|---------|----------|
| Bot doesn't respond | Check `TELEGRAM_BOT_TOKEN` is correct and ngrok is running |
| `Webhook registration failed` | Make sure `TELEGRAM_WEBHOOK_URL` is the current ngrok HTTPS URL, no trailing slash |
| `AuthenticationError` from Claude | Check `ANTHROPIC_API_KEY` and ensure billing is set up at console.anthropic.com |
| ngrok URL changes | Restart ngrok → update `TELEGRAM_WEBHOOK_URL` in `.env` → restart `python main.py` |
| OCR not working | Install Tesseract: `sudo apt install tesseract-ocr` |
| Port 8000 in use | Set `APP_PORT=8001` in `.env` and run `ngrok http 8001` |

---

## 🗺️ Roadmap

- [ ] Google Calendar sync
- [ ] Google Sheets expense export
- [ ] Voice message transcription (Whisper)
- [ ] Multi-user support with user isolation
- [ ] PostgreSQL backend for production
- [ ] Web dashboard (read-only view)
- [ ] n8n workflow triggers

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

## 🙏 Acknowledgements

- [Anthropic](https://anthropic.com) — Claude API
- [FastAPI](https://fastapi.tiangolo.com) — web framework
- [python-telegram-bot](https://github.com/python-telegram-bot) community
- [ngrok](https://ngrok.com) — local tunnelling
