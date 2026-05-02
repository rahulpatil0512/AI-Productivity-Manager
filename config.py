import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_WEBHOOK_URL = os.getenv("TELEGRAM_WEBHOOK_URL", "")

# Anthropic / Claude
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

# Storage paths
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
SCHEDULE_FILE = os.path.join(DATA_DIR, "schedule.json")
EXPENSES_FILE = os.path.join(DATA_DIR, "expenses.json")
PEOPLE_FILE = os.path.join(DATA_DIR, "people.json")
RESUMES_FILE = os.path.join(DATA_DIR, "resumes.json")
CONTEXT_FILE = os.path.join(DATA_DIR, "context.json")

# App
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
