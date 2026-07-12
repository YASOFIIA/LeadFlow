from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Tuple
from domain.entities.lead import Lead

class ILeadRepository(ABC):
    @abstractmethod
    async def get_lead_by_user_id(self, telegram_user_id: int) -> Optional[Lead]:
        pass

    @abstractmethod
    async def save_lead(self, lead: Lead) -> None:
        pass

    @abstractmethod
    async def get_failed_leads(self) -> List[Lead]:
        pass

    @abstractmethod
    async def get_stats(self) -> List[Tuple[str, int]]:
        pass

class IChatHistoryRepository(ABC):
    @abstractmethod
    async def get_chat_history(self, telegram_user_id: int) -> List[Dict[str, str]]:
        pass

    @abstractmethod
    async def add_chat_message(self, telegram_user_id: int, role: str, content: str) -> None:
        pass

    @abstractmethod
    async def clear_chat_history(self, telegram_user_id: int) -> None:
        pass
