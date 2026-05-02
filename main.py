"""
AI Personal Life OS — Main Application Entry Point
"""
import asyncio
import logging
import os
import sys

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(__file__))

from api.routes import router
from config import APP_HOST, APP_PORT, DEBUG, TELEGRAM_WEBHOOK_URL, DATA_DIR
from services.notification_service import run_reminder_loop, load_reminders_from_tasks
from services.telegram_service import send_message, set_webhook

# ── Logging ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("ai_life_os.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

# ── FastAPI App ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Personal Life OS",
    description="AI-powered personal assistant for students — Telegram interface",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


# ── Startup ──────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    """Run startup tasks: ensure data dir, set webhook, start reminder loop."""
    logger.info("Starting AI Personal Life OS...")

    # Ensure data directory and files exist
    _init_data_files()

    # Register Telegram webhook (if URL configured)
    if TELEGRAM_WEBHOOK_URL:
        webhook_url = f"{TELEGRAM_WEBHOOK_URL.rstrip('/')}/webhook"
        ok = await set_webhook(webhook_url)
        if ok:
            logger.info(f"Telegram webhook registered: {webhook_url}")
        else:
            logger.warning("Webhook registration failed — check TELEGRAM_WEBHOOK_URL")
    else:
        logger.warning(
            "TELEGRAM_WEBHOOK_URL not set. "
            "Webhook not registered. Set it in .env to receive Telegram messages."
        )

    # Load pending reminders and start background loop
    # chat_id=0 means reminders loaded from tasks will need real chat_ids to fire
    # They get real chat_ids when users interact (set per task at creation time)
    asyncio.create_task(run_reminder_loop(send_message))
    logger.info("Reminder background loop started.")
    logger.info("Startup complete. AI Life OS is ready.")


@app.on_event("shutdown")
async def shutdown():
    logger.info("Shutting down AI Personal Life OS...")


# ── Data Initialisation ───────────────────────────────────────────────────────
def _init_data_files():
    """Create data directory and seed empty JSON files if they don't exist."""
    import json

    os.makedirs(DATA_DIR, exist_ok=True)

    defaults = {
        "tasks.json": [],
        "schedule.json": [],
        "expenses.json": [],
        "people.json": {},
        "resumes.json": [],
        "context.json": {},
        "career_applications.json": [],
    }

    for filename, default in defaults.items():
        fpath = os.path.join(DATA_DIR, filename)
        if not os.path.exists(fpath):
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(default, f, indent=2)
            logger.info(f"Initialised data file: {filename}")


# ── Entry Point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=APP_HOST,
        port=APP_PORT,
        reload=DEBUG,
        log_level="debug" if DEBUG else "info",
    )
