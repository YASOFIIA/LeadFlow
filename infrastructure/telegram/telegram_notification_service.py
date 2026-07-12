import html
import logging
from telegram.ext import Application
from domain.entities.lead import Lead
from domain.interfaces.services import INotificationService

logger = logging.getLogger(__name__)


class TelegramNotificationService(INotificationService):
    def __init__(self, application: Application, admin_chat_id: int):
        self.application = application
        self.admin_chat_id = admin_chat_id

    async def notify_new_lead(self, lead: Lead) -> None:
        if not self.admin_chat_id:
            return

        try:
            admin_msg = (
                f"🔔 <b>New Lead Captured!</b>\n\n"
                f"ID: {html.escape(str(lead.lead_id))}\n"
                f"Telegram ID: {lead.telegram_user_id}\n"
                f"Username: @{html.escape(lead.telegram_username or 'N/A')}\n\n"
                f"👤 <b>Name</b>: {html.escape(lead.name or 'N/A')}\n"
                f"📞 <b>Contact</b>: {html.escape(lead.contact or 'N/A')}\n"
                f"💼 <b>Service</b>: {html.escape(lead.service_interested or 'N/A')}\n"
                f"💰 <b>Budget</b>: {html.escape(lead.budget or 'N/A')}\n"
                f"⏳ <b>Timeline</b>: {html.escape(lead.timeline or 'N/A')}\n"
                f"📝 <b>Extra Notes</b>: {html.escape(lead.extra_details or 'None')}"
            )
            await self.application.bot.send_message(
                chat_id=self.admin_chat_id,
                text=admin_msg,
                parse_mode="HTML",
            )
        except Exception as e:
            logger.error(f"Failed to send admin notification: {e}")
