import logging
from telegram import Update
from telegram.ext import ContextTypes
from application.use_cases.chat_use_case import ChatUseCase
from application.use_cases.admin_use_case import AdminUseCase

logger = logging.getLogger(__name__)

def get_use_case(context: ContextTypes.DEFAULT_TYPE) -> ChatUseCase:
    return context.bot_data["chat_use_case"]

def get_admin_use_case(context: ContextTypes.DEFAULT_TYPE) -> AdminUseCase:
    return context.bot_data["admin_use_case"]

def extract_metadata(update: Update) -> dict:
    metadata = {}
    user = update.effective_user
    chat = update.effective_chat
    if user:
        metadata["user_id"] = user.id
        metadata["username"] = user.username
        metadata["first_name"] = user.first_name
        metadata["last_name"] = user.last_name
        metadata["language_code"] = user.language_code
    if chat:
        metadata["chat_id"] = chat.id
    return metadata

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    use_case = get_use_case(context)
    metadata = extract_metadata(update)
    reply = await use_case.start_session(metadata["user_id"], metadata)
    await update.message.reply_text(reply)

async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    use_case = get_use_case(context)
    metadata = extract_metadata(update)
    reply = await use_case.reset_session(metadata["user_id"], metadata)
    await update.message.reply_text(reply)

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    use_case = get_use_case(context)
    user_id = update.effective_user.id
    status = await use_case.get_status(user_id)
    if not status:
        await update.message.reply_text("I don't have any active request for you. Type /start to begin.")
    else:
        await update.message.reply_text(f"Here is what I have so far:\n\n{status}", parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "I am an AI assistant for Avedsoft. I can help you submit a request for our digital services.\n"
        "Commands:\n"
        "/start - Start a new request\n"
        "/reset or /cancel - Clear current request\n"
        "/status - See what I've noted down\n"
        "/help - Show this message"
    )
    await update.message.reply_text(help_text)

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    use_case = get_use_case(context)
    metadata = extract_metadata(update)
    
    await update.message.chat.send_action(action="typing")
    
    reply = await use_case.handle_user_message(metadata["user_id"], update.message.text, metadata)
    await update.message.reply_text(reply)

async def handle_non_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "I can only process text messages at the moment. "
        "Please describe your request in text. 📝"
    )

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Exception while handling an update: {context.error}", exc_info=context.error)
    if update and hasattr(update, "effective_message") and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "Something went wrong. Please try again or use /reset."
            )
        except Exception:
            pass

async def admin_failed_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_id = context.bot_data.get("admin_chat_id")
    if not admin_id or update.effective_user.id != admin_id:
        logger.warning(f"Unauthorized admin command attempt by user {update.effective_user.id}")
        return

    use_case = get_admin_use_case(context)
    failed_leads = await use_case.get_failed_leads()
    if not failed_leads:
        await update.message.reply_text("No failed leads.")
        return
    msg = "Failed leads:\n" + "\n".join(
        [f"- {lead.lead_id} (@{lead.telegram_username or 'N/A'})" for lead in failed_leads]
    )
    await update.message.reply_text(msg)

async def admin_resend_failed_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_id = context.bot_data.get("admin_chat_id")
    if not admin_id or update.effective_user.id != admin_id:
        logger.warning(f"Unauthorized admin command attempt by user {update.effective_user.id}")
        return

    use_case = get_admin_use_case(context)
    failed_leads = await use_case.get_failed_leads()
    if not failed_leads:
        await update.message.reply_text("No failed leads to resend.")
        return

    success_count, fail_count = await use_case.resend_failed_leads()

    await update.message.reply_text(
        f"Resend complete: {success_count} succeeded, {fail_count} still failed."
    )

async def admin_stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_id = context.bot_data.get("admin_chat_id")
    if not admin_id or update.effective_user.id != admin_id:
        logger.warning(f"Unauthorized admin command attempt by user {update.effective_user.id}")
        return

    use_case = get_admin_use_case(context)
    rows = await use_case.get_stats()
    if not rows:
        await update.message.reply_text("No leads yet.")
        return
    msg = "Stats:\n" + "\n".join([f"{status}: {count}" for status, count in rows])
    await update.message.reply_text(msg)
