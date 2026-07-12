import logging
from telegram.ext import Application, CommandHandler, MessageHandler, filters
import config
from infrastructure.database.sqlite_repository import SqliteRepository
from infrastructure.ai.gemini_service import GeminiLlmService
from infrastructure.webhook.http_webhook_service import HttpWebhookService
from infrastructure.telegram.telegram_notification_service import TelegramNotificationService
from application.use_cases.chat_use_case import ChatUseCase
from application.use_cases.admin_use_case import AdminUseCase
from presentation.telegram.handlers import (
    start_command, handle_text_message, reset_command, status_command, help_command,
    admin_failed_command, admin_resend_failed_command, admin_stats_command,
    handle_non_text_message, error_handler
)

logger = logging.getLogger(__name__)

async def post_init(application: Application):
    # Setup Infrastructure
    sqlite_repo = SqliteRepository()
    await sqlite_repo.init_db()
    
    llm_service = GeminiLlmService(api_key=config.GEMINI_API_KEY, model_name=config.LLM_MODEL)
    webhook_service = HttpWebhookService(webhook_url=config.WEBHOOK_URL)
    notification_service = TelegramNotificationService(application=application, admin_chat_id=config.ADMIN_CHAT_ID)
    
    # Setup Application Use Cases
    chat_use_case = ChatUseCase(
        lead_repo=sqlite_repo,
        chat_repo=sqlite_repo,
        llm_service=llm_service,
        webhook_service=webhook_service,
        notification_service=notification_service
    )
    
    admin_use_case = AdminUseCase(
        lead_repo=sqlite_repo,
        webhook_service=webhook_service
    )
    
    # Inject into application context for handlers to access
    application.bot_data["chat_use_case"] = chat_use_case
    application.bot_data["admin_use_case"] = admin_use_case
    application.bot_data["sqlite_repo"] = sqlite_repo
    application.bot_data["webhook_service"] = webhook_service
    application.bot_data["admin_chat_id"] = config.ADMIN_CHAT_ID

async def post_shutdown(application: Application):
    sqlite_repo = application.bot_data.get("sqlite_repo")
    if sqlite_repo:
        await sqlite_repo.close()
    logger.info("Database connection closed.")

def main():
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO
    )
    logger.info("Starting Lead Capture Bot...")
    
    if not config.TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN is not set. Exiting.")
        return
        
    application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).post_init(post_init).post_shutdown(post_shutdown).build()

    # Add handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler(["reset", "cancel"], reset_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("admin_failed", admin_failed_command))
    application.add_handler(CommandHandler("admin_resend_failed", admin_resend_failed_command))
    application.add_handler(CommandHandler("admin_stats", admin_stats_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message))
    application.add_handler(MessageHandler(filters.ALL & ~filters.TEXT & ~filters.COMMAND, handle_non_text_message))
    application.add_error_handler(error_handler)

    # Run bot
    logger.info("Bot is polling for updates...")
    application.run_polling()

if __name__ == "__main__":
    main()
