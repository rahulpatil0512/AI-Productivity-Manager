import logging
from typing import Optional
import io

logger = logging.getLogger(__name__)


def extract_text_from_image(image_bytes: bytes) -> Optional[str]:
    """
    Extract text from image bytes using pytesseract.
    Falls back gracefully if pytesseract is not installed.
    """
    try:
        import pytesseract
        from PIL import Image

        image = Image.open(io.BytesIO(image_bytes))
        # Convert to RGB if needed
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        text = pytesseract.image_to_string(image)
        return text.strip()
    except ImportError:
        logger.warning("pytesseract not installed. OCR unavailable.")
        return None
    except Exception as e:
        logger.error(f"OCR error: {e}")
        return None


def extract_text_from_file(file_path: str) -> Optional[str]:
    """Extract text from an image file on disk."""
    try:
        with open(file_path, "rb") as f:
            return extract_text_from_image(f.read())
    except OSError as e:
        logger.error(f"Error reading image file: {e}")
        return None
