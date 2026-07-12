from typing import Tuple, Dict, Any, Optional
import logging
from datetime import datetime, timezone
from domain.entities.lead import Lead
from domain.entities.ai_response import AIResponse
from domain.interfaces.repository import ILeadRepository, IChatHistoryRepository
from domain.interfaces.services import ILlmService, IWebhookService, INotificationService

logger = logging.getLogger(__name__)

class ChatUseCase:
    def __init__(
        self,
        lead_repo: ILeadRepository,
        chat_repo: IChatHistoryRepository,
        llm_service: ILlmService,
        webhook_service: IWebhookService,
        notification_service: INotificationService
    ):
        self.lead_repo = lead_repo
        self.chat_repo = chat_repo
        self.llm_service = llm_service
        self.webhook_service = webhook_service
        self.notification_service = notification_service

    def _apply_metadata(self, lead: Lead, metadata: Dict[str, Any]) -> Lead:
        if "user_id" in metadata:
            lead.telegram_user_id = metadata["user_id"]
        if "username" in metadata:
            lead.telegram_username = metadata["username"]
        if "first_name" in metadata:
            lead.telegram_first_name = metadata["first_name"]
        if "last_name" in metadata:
            lead.telegram_last_name = metadata["last_name"]
        if "language_code" in metadata:
            lead.telegram_language_code = metadata["language_code"]
        if "chat_id" in metadata:
            lead.telegram_chat_id = metadata["chat_id"]
        return lead

    def _should_submit_lead(self, ai_response: AIResponse, lead: Lead) -> bool:
        has_name = bool(lead.name)
        has_project_context = bool(lead.service_interested or lead.extra_details)
        has_explicit_contact = bool(lead.contact)

        return all([
            ai_response.next_action == "submit_lead",
            ai_response.confidence >= 0.85,
            has_name,
            has_project_context,
            has_explicit_contact,
            lead.status != "submitted"
        ])

    async def start_session(self, user_id: int, metadata: Dict[str, Any]) -> str:
        await self.chat_repo.clear_chat_history(user_id)
        
        lead = Lead()
        lead = self._apply_metadata(lead, metadata)
        await self.lead_repo.save_lead(lead)
        
        welcome_msg = (
            "Hi! 👋\n\n"
            "Tell me what you'd like to build or improve, and I'll help pass the request to the right person."
        )
        
        await self.chat_repo.add_chat_message(user_id, "assistant", welcome_msg)
        return welcome_msg

    async def reset_session(self, user_id: int, metadata: Dict[str, Any]) -> str:
        await self.chat_repo.clear_chat_history(user_id)
        
        lead = Lead()
        lead = self._apply_metadata(lead, metadata)
        await self.lead_repo.save_lead(lead)
        
        return "Session reset. Let's start over! What do you need help with?"

    async def get_status(self, user_id: int) -> Optional[str]:
        lead = await self.lead_repo.get_lead_by_user_id(user_id)
        if not lead:
            return None
        return lead.get_summary()

    async def handle_user_message(self, user_id: int, text: str, metadata: Dict[str, Any]) -> str:
        lead = await self.lead_repo.get_lead_by_user_id(user_id)
        if not lead or lead.status == "submitted":
            lead = Lead()
            lead = self._apply_metadata(lead, metadata)
            await self.chat_repo.clear_chat_history(user_id)
        else:
            lead = self._apply_metadata(lead, metadata)

        history = await self.chat_repo.get_chat_history(user_id)
        
        ai_response, updated_lead = await self.llm_service.process_message(
            user_message=text,
            chat_history=history,
            current_lead=lead
        )
        
        if not ai_response:
            return "Sorry, my AI brain is having a temporary hiccup. Please try again in a moment."

        logger.info(
            f"[SUBMIT CHECK] action={ai_response.next_action}, confidence={ai_response.confidence:.2f}, "
            f"name={updated_lead.name!r}, contact={updated_lead.contact!r}, "
            f"service={updated_lead.service_interested!r}, extra={updated_lead.extra_details!r}, "
            f"status={updated_lead.status}, should_submit={self._should_submit_lead(ai_response, updated_lead)}"
        )
            
        bot_reply = ai_response.reply_to_user
        
        await self.chat_repo.add_chat_message(user_id, "user", text)
        await self.chat_repo.add_chat_message(user_id, "assistant", bot_reply)
        
        if self._should_submit_lead(ai_response, updated_lead):
            updated_lead.submitted_at = datetime.now(timezone.utc)
            
            success = await self.webhook_service.send_lead(updated_lead)
            
            if success:
                updated_lead.status = "submitted"
                await self.lead_repo.save_lead(updated_lead)
                await self.notification_service.notify_new_lead(updated_lead)
                bot_reply += "\n\nThank you, I have passed your request to our manager 🙌 They will contact you shortly using the details you provided."
            else:
                updated_lead.status = "failed"
                await self.lead_repo.save_lead(updated_lead)
                logger.error(f"Webhook failed for lead {updated_lead.lead_id}, admin NOT notified.")
                bot_reply += "\n\nI've saved your request but had a temporary issue submitting it. Our team will follow up shortly."
        else:
            await self.lead_repo.save_lead(updated_lead)

        return bot_reply
