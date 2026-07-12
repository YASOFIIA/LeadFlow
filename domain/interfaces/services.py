from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Optional
from domain.entities.lead import Lead
from domain.entities.ai_response import AIResponse

class ILlmService(ABC):
    @abstractmethod
    async def process_message(
        self, 
        user_message: str, 
        chat_history: List[Dict[str, str]], 
        current_lead: Lead
    ) -> Tuple[Optional[AIResponse], Lead]:
        pass

class IWebhookService(ABC):
    @abstractmethod
    async def send_lead(self, lead: Lead) -> bool:
        pass

class INotificationService(ABC):
    @abstractmethod
    async def notify_new_lead(self, lead: Lead) -> None:
        pass
