"""Prescription request and response schemas."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.utils.validators import validate_days_of_week, validate_hhmm_list

ScheduleType = Literal["daily", "weekly", "custom"]
PrescriptionStatus = Literal["active", "completed", "paused"]


class PrescriptionCreate(BaseModel):
    medicine_id: uuid.UUID
    dosage: str = Field(..., min_length=1, max_length=120)
    frequency: str = Field(..., min_length=1, max_length=120)
    schedule_type: ScheduleType = "daily"
    scheduled_times: list[str] = Field(..., min_length=1)
    days_of_week: list[int] = Field(default_factory=list)
    start_date: date
    end_date: date | None = None
    notes: str | None = Field(default="", max_length=2000)
    status: PrescriptionStatus = "active"

    @field_validator("scheduled_times")
    @classmethod
    def check_times(cls, v: list[str]) -> list[str]:
        return validate_hhmm_list(v)

    @field_validator("days_of_week")
    @classmethod
    def check_days(cls, v: list[int]) -> list[int]:
        return validate_days_of_week(v)

    @model_validator(mode="after")
    def check_dates(self):
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("End date must be on or after start date.")
        if self.schedule_type in ("weekly", "custom") and not self.days_of_week:
            raise ValueError("Please select at least one day of the week for weekly or custom schedules.")
        return self


class PrescriptionUpdate(BaseModel):
    dosage: str | None = Field(default=None, min_length=1, max_length=120)
    frequency: str | None = Field(default=None, min_length=1, max_length=120)
    schedule_type: ScheduleType | None = None
    scheduled_times: list[str] | None = None
    days_of_week: list[int] | None = None
    start_date: date | None = None
    end_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)
    status: PrescriptionStatus | None = None

    @field_validator("scheduled_times")
    @classmethod
    def check_times(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return validate_hhmm_list(v)

    @field_validator("days_of_week")
    @classmethod
    def check_days(cls, v: list[int] | None) -> list[int] | None:
        if v is None:
            return None
        return validate_days_of_week(v)


class PrescriptionResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    medicine_id: uuid.UUID
    medicine_name: str
    medicine_type: str
    medicine_instructions: str
    dosage: str
    frequency: str
    schedule_type: str
    scheduled_times: list[str]
    days_of_week: list[int]
    start_date: date
    end_date: date | None
    notes: str | None
    status: str
    created_at: datetime
    updated_at: datetime
