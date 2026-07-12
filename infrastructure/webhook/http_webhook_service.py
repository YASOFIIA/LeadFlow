import json
import logging
import httpx
import asyncio
from pathlib import Path
from domain.entities.lead import Lead
from domain.interfaces.services import IWebhookService

logger = logging.getLogger(__name__)

class HttpWebhookService(IWebhookService):
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    async def send_lead(self, lead: Lead) -> bool:
        if not self.webhook_url:
            logger.error("No WEBHOOK_URL configured. Falling back to local backup.")
            self._backup_lead_to_file(lead)
            return False

        lead_dict = lead.model_dump(mode='json')
        lead_dict["idempotency_key"] = f"leadflow:{lead.lead_id}"
        lead_data = json.dumps(lead_dict)

        max_retries = 3
        base_delay = 2

        async with httpx.AsyncClient() as client:
            for attempt in range(max_retries):
                try:
                    response = await client.post(
                        self.webhook_url,
                        content=lead_data,
                        headers={"Content-Type": "application/json"},
                        timeout=10.0
                    )
                    response.raise_for_status()
                    logger.info(f"Successfully sent lead for user {lead.telegram_user_id} to webhook.")
                    return True
                except Exception as e:
                    logger.error(f"Attempt {attempt + 1} failed to send lead to webhook: {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(base_delay ** (attempt + 1))
                    else:
                        logger.error(f"Lead submit failed permanently: lead_id={lead.lead_id}, telegram_user_id={lead.telegram_user_id}")
                        self._backup_lead_to_file(lead)
                        return False
        return False

    def _backup_lead_to_file(self, lead: Lead):
        backup_file = Path("data/leads_backup.jsonl")
        backup_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(backup_file, "a", encoding="utf-8") as f:
                f.write(lead.model_dump_json() + "\n")
            logger.info(f"Lead saved locally to {backup_file}.")
        except Exception as e:
            logger.error(f"Failed to write lead to local backup: {e}")
