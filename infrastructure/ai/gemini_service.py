import logging
import json
from typing import List, Dict, Tuple, Optional
from google import genai
from google.genai import types
from domain.entities.lead import Lead
from domain.entities.ai_response import AIResponse
from domain.interfaces.services import ILlmService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are an AI lead qualification assistant for a digital agency.
Your job is to understand messy user messages, extract structured lead information in the background, and decide the next best action.

Do not behave like a form.
Do not show tables.
Do not ask multiple questions at once.
Do not use confirmation buttons.

## Required fields before submit
You MUST collect ALL of these before submitting:
1. name — the user's name. Always ask for it early in the conversation if not provided yet.
2. contact — explicit contact info (phone, email, or preferred contact method). Ask near the end.
3. service_interested or extra_details — what the user needs.

If any of these are missing, do NOT set next_action to "submit_lead". Instead, ask for the missing information naturally.

## Conversation flow
1. Greet and understand what the user needs (service/project).
2. Ask for their name if not yet provided.
3. Clarify details: budget, timeline, specifics.
4. Ask for contact information (phone, email, or preferred way to reach them).
5. Only then submit.

## Important rules about contact
- Telegram username may be available from platform metadata. Store it separately as telegram_username.
- Do NOT treat telegram_username as the lead contact.
- Only set lead_info.contact when the user explicitly provides contact information in the chat.

## Submit conditions
Submit the lead ONLY when ALL of these are true:
- the user's name is known;
- explicit contact information was provided by the user;
- the project/request is clear enough for a manager;
- there is no major ambiguity blocking handoff.

Return JSON with:
- reply_to_user (string)
- lead_info (object with: name, contact, service_interested, budget, timeline, extra_details — all nullable strings)
- next_action (one of: ask_project_info, ask_clarification, ask_contact, submit_lead, off_topic)
- confidence (float between 0 and 1)
- missing_fields (array of strings)
- submit_reason (nullable string)
"""


class GeminiLlmService(ILlmService):
    def __init__(self, api_key: str, model_name: str = "gemini-1.5-pro"):
        self.model_name = model_name
        if api_key:
            self.client = genai.Client(api_key=api_key)
        else:
            self.client = None
            logger.warning("GEMINI_API_KEY is not set.")

    async def process_message(
        self,
        user_message: str,
        chat_history: List[Dict[str, str]],
        current_lead: Lead
    ) -> Tuple[Optional[AIResponse], Lead]:
        if not self.client:
            return None, current_lead

        current_state_str = (
            f"\n\nCurrent extracted state (do not lose these unless user corrects them):\n"
            f"Name: {current_lead.name}\n"
            f"Contact: {current_lead.contact}\n"
            f"Service: {current_lead.service_interested}\n"
            f"Budget: {current_lead.budget}\n"
            f"Timeline: {current_lead.timeline}\n"
            f"Extra: {current_lead.extra_details}\n"
        )

        full_system_prompt = SYSTEM_PROMPT + current_state_str

        # Build conversation history for the new SDK
        MAX_HISTORY_MESSAGES = 20
        if len(chat_history) > MAX_HISTORY_MESSAGES:
            chat_history = chat_history[-MAX_HISTORY_MESSAGES:]

        contents = []
        for msg in chat_history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))

        # Append the new user message
        contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=full_system_prompt,
                    response_mime_type="application/json",
                    temperature=0.2,
                    max_output_tokens=2048,
                )
            )

            raw_text = response.text.strip()
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:]
            elif raw_text.startswith("```"):
                raw_text = raw_text[3:]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]
            raw_text = raw_text.strip()

            ai_response = AIResponse.model_validate_json(raw_text)

            lead_dict = ai_response.lead_info
            if lead_dict:
                if lead_dict.name is not None:
                    current_lead.name = lead_dict.name
                if lead_dict.contact is not None:
                    current_lead.contact = lead_dict.contact
                if lead_dict.service_interested is not None:
                    current_lead.service_interested = lead_dict.service_interested
                if lead_dict.budget is not None:
                    current_lead.budget = lead_dict.budget
                if lead_dict.timeline is not None:
                    current_lead.timeline = lead_dict.timeline
                if lead_dict.extra_details is not None:
                    current_lead.extra_details = lead_dict.extra_details

            return ai_response, current_lead

        except Exception as e:
            logger.error(f"Error calling Gemini API: {e}")
            return None, current_lead
