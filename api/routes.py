import logging
from fastapi import APIRouter, Request, HTTPException
from services.telegram_service import send_message, download_file
from agents.orchestrator import process_message

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "AI Life OS"}


@router.post("/webhook")
async def telegram_webhook(request: Request):
    """
    Receive updates from Telegram and route through the orchestrator.
    Telegram sends JSON with an 'update_id' and either 'message' or 'callback_query'.
    """
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    message = data.get("message") or data.get("edited_message")
    if not message:
        # Ignore non-message updates (e.g. inline queries)
        return {"ok": True}

    chat_id = message.get("chat", {}).get("id")
    if not chat_id:
        return {"ok": True}

    user_text = message.get("text") or message.get("caption") or ""
    image_bytes = None

    # Handle photo messages
    photos = message.get("photo")
    if photos:
        # Telegram sends multiple resolutions; take the largest
        largest_photo = max(photos, key=lambda p: p.get("file_size", 0))
        file_id = largest_photo.get("file_id")
        if file_id:
            image_bytes = await download_file(file_id)
            if not user_text:
                user_text = "[image]"

    # Handle document (PDF/image sent as file)
    document = message.get("document")
    if document and not image_bytes:
        mime = document.get("mime_type", "")
        if mime.startswith("image/"):
            file_id = document.get("file_id")
            if file_id:
                image_bytes = await download_file(file_id)

    if not user_text and not image_bytes:
        await send_message(chat_id, "I can handle text and images. What's on your mind?")
        return {"ok": True}

    try:
        response = await process_message(
            chat_id=chat_id,
            user_message=user_text,
            image_bytes=image_bytes,
        )
        await send_message(chat_id, response)
    except Exception as e:
        logger.error(f"Processing error for chat {chat_id}: {e}", exc_info=True)
        await send_message(chat_id, "I hit an error. Please try again in a moment.")

    return {"ok": True}


@router.get("/test")
async def test_endpoint():
    """Quick test that the server is running."""
    return {
        "status": "running",
        "message": "AI Personal Life OS is alive!",
    }
