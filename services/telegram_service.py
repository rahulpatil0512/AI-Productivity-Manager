import httpx
import logging
from typing import Optional
from config import TELEGRAM_BOT_TOKEN

logger = logging.getLogger(__name__)
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


async def send_message(chat_id: int, text: str, parse_mode: str = "Markdown") -> bool:
    """Send a text message to a Telegram chat."""
    # Telegram max message length is 4096 chars
    chunks = [text[i : i + 4000] for i in range(0, len(text), 4000)]
    success = True
    async with httpx.AsyncClient() as client:
        for chunk in chunks:
            try:
                resp = await client.post(
                    f"{TELEGRAM_API}/sendMessage",
                    json={"chat_id": chat_id, "text": chunk, "parse_mode": parse_mode},
                    timeout=10,
                )
                if resp.status_code != 200:
                    logger.error(f"Telegram send error: {resp.text}")
                    success = False
            except Exception as e:
                logger.error(f"Telegram send exception: {e}")
                success = False
    return success


async def send_message_plain(chat_id: int, text: str) -> bool:
    """Send a plain text message (no markdown parsing)."""
    return await send_message(chat_id, text, parse_mode="")


async def download_file(file_id: str) -> Optional[bytes]:
    """Download a file from Telegram by file_id. Returns raw bytes."""
    async with httpx.AsyncClient() as client:
        try:
            # Step 1: Get file path
            resp = await client.get(
                f"{TELEGRAM_API}/getFile", params={"file_id": file_id}, timeout=10
            )
            data = resp.json()
            if not data.get("ok"):
                logger.error(f"getFile failed: {data}")
                return None
            file_path = data["result"]["file_path"]

            # Step 2: Download file
            file_url = f"https://api.telegram.org/file/bot{TELEGRAM_BOT_TOKEN}/{file_path}"
            file_resp = await client.get(file_url, timeout=30)
            return file_resp.content
        except Exception as e:
            logger.error(f"File download error: {e}")
            return None


async def set_webhook(url: str) -> bool:
    """Register webhook URL with Telegram."""
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{TELEGRAM_API}/setWebhook", json={"url": url}, timeout=10
            )
            data = resp.json()
            logger.info(f"Webhook set: {data}")
            return data.get("ok", False)
        except Exception as e:
            logger.error(f"Webhook set error: {e}")
            return False
