from typing import List, Tuple
from domain.entities.lead import Lead
from domain.interfaces.repository import ILeadRepository
from domain.interfaces.services import IWebhookService

class AdminUseCase:
    def __init__(self, lead_repo: ILeadRepository, webhook_service: IWebhookService):
        self.lead_repo = lead_repo
        self.webhook_service = webhook_service

    async def get_failed_leads(self) -> List[Lead]:
        return await self.lead_repo.get_failed_leads()

    async def get_stats(self) -> List[Tuple[str, int]]:
        return await self.lead_repo.get_stats()

    async def resend_failed_leads(self) -> Tuple[int, int]:
        failed_leads = await self.lead_repo.get_failed_leads()
        success_count = 0
        fail_count = 0
        
        for lead in failed_leads:
            success = await self.webhook_service.send_lead(lead)
            if success:
                lead.status = "submitted"
                await self.lead_repo.save_lead(lead)
                success_count += 1
            else:
                fail_count += 1
                
        return success_count, fail_count
