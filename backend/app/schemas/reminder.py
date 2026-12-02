"""Reminder and medication log schemas."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ReminderStatus = Literal["pending", "taken", "missed", "skipped"]


class ReminderCreate(BaseModel):
    prescription_id: uuid.UUID
    scheduled_at: datetime


class ReminderUpdate(BaseModel):
    scheduled_at: datetime | None = None
    status: ReminderStatus | None = None


class ReminderActionRequest(BaseModel):
    notes: str | None = Field(default="", max_length=1000)


class ReminderSnoozeRequest(BaseModel):
    snooze_minutes: int = Field(default=15, ge=5, le=240)
    notes: str | None = Field(default="", max_length=1000)


class ReminderResponse(BaseModel):
    id: uuid.UUID
    prescription_id: uuid.UUID
    patient_id: uuid.UUID
    medicine_id: uuid.UUID
    medicine_name: str
    medicine_type: str
    dosage: str
    instructions: str
    scheduled_at: datetime
    effective_at: datetime
    status: str
    snoozed_until: datetime | None
    created_at: datetime
    updated_at: datetime


class MedicationLogResponse(BaseModel):
    id: uuid.UUID
    reminder_id: uuid.UUID
    patient_id: uuid.UUID
    medicine_name: str
    dosage: str
    action: str
    action_time: datetime
    scheduled_at: datetime
    notes: str | None
