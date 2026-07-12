from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime, timezone
import uuid

class Lead(BaseModel):
    name: Optional[str] = Field(None, description="The name of the user/lead.")
    contact: Optional[str] = Field(None, description="The contact information (phone, email, or Telegram handle).")
    service_interested: Optional[str] = Field(None, description="The service or product the user is interested in.")
    budget: Optional[str] = Field(None, description="Approximate budget for the project/service.")
    timeline: Optional[str] = Field(None, description="Timeline or how soon they need the service.")
    extra_details: Optional[str] = Field(None, description="Any additional details or notes.")
    
    # Metadata fields
    telegram_user_id: Optional[int] = None
    telegram_username: Optional[str] = None
    telegram_chat_id: Optional[int] = None
    telegram_first_name: Optional[str] = None
    telegram_last_name: Optional[str] = None
    telegram_language_code: Optional[str] = None
    
    status: Literal["collecting", "ready", "submitted", "failed"] = "collecting"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    submitted_at: Optional[datetime] = None
    lead_id: str = Field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def has_required_submit_data(self) -> bool:
        """Returns True if minimum required data for a submit is present."""
        return bool(self.name and (self.service_interested or self.extra_details) and self.contact)
    
    def get_summary(self) -> str:
        """Returns a formatted string summary of the lead data."""
        return (
            f"👤 *Name*: {self.name or 'Not provided'}\n"
            f"📞 *Contact*: {self.contact or 'Not provided'}\n"
            f"💼 *Service*: {self.service_interested or 'Not provided'}\n"
            f"💰 *Budget*: {self.budget or 'Not provided'}\n"
            f"⏳ *Timeline*: {self.timeline or 'Not provided'}\n"
            f"📝 *Extra Notes*: {self.extra_details or 'None'}"
        )
