import os
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-1.5-pro")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")

# Convert ADMIN_CHAT_ID to integer if it exists
if ADMIN_CHAT_ID:
    try:
        ADMIN_CHAT_ID = int(ADMIN_CHAT_ID)
    except ValueError:
        logger.warning("ADMIN_CHAT_ID is not a valid integer. Check your .env file.")
        ADMIN_CHAT_ID = None

if WEBHOOK_URL and not WEBHOOK_URL.startswith(("http://", "https://")):
    logger.warning("WEBHOOK_URL does not start with http:// or https://. Check your .env file.")
    WEBHOOK_URL = None

# Check required env vars
if not TELEGRAM_BOT_TOKEN:
    logger.warning("TELEGRAM_BOT_TOKEN is not set in .env")
if not GEMINI_API_KEY:
    logger.warning("GEMINI_API_KEY is not set in .env")
if not WEBHOOK_URL:
    logger.warning("WEBHOOK_URL is not set in .env")
