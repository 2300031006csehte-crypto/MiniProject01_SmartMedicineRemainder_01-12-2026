"""AI assistant schemas."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    patient_id: uuid.UUID | None = None
    previous_interaction_id: str | None = None
    days: int = Field(default=30, ge=1, le=365)


class AIChatResponse(BaseModel):
    reply: str
    interaction_id: str | None = None
    model_used: str
    used_fallback: bool = False
    safety_notice: str
    adherence_snapshot: dict


class AIInsightResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    insight_type: str
    insight_text: str
    generated_at: datetime
    date_range_start: date
    date_range_end: date

    model_config = {"from_attributes": True}


class AIAnalyzeRequest(BaseModel):
    patient_id: uuid.UUID | None = None
    days: int = Field(default=30, ge=7, le=365)
