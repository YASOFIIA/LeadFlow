from typing import Literal
from pydantic import BaseModel, Field, field_validator

class ExtractedLeadInfo(BaseModel):
    name: str | None = None
    contact: str | None = None
    service_interested: str | None = None
    budget: str | None = None
    timeline: str | None = None
    extra_details: str | None = None

VALID_ACTIONS = {"ask_project_info", "ask_clarification", "ask_contact", "submit_lead", "off_topic"}

class AIResponse(BaseModel):
    reply_to_user: str
    lead_info: ExtractedLeadInfo
    next_action: str
    confidence: float = Field(ge=0, le=1)
    missing_fields: list[str] = []
    submit_reason: str | None = None

    @field_validator("next_action", mode="before")
    @classmethod
    def normalize_next_action(cls, v: str) -> str:
        if v in VALID_ACTIONS:
            return v
        return "ask_clarification"

    @field_validator("confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, v) -> float:
        v = float(v)
        if v > 1:
            v = v / 100
        return max(0.0, min(1.0, v))
