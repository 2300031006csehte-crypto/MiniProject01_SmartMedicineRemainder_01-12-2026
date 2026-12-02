"""User, patient, and caregiver schemas."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class UserProfileResponse(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    phone: str | None
    role: Literal["patient", "caregiver"]
    timezone: str
    patient_id: uuid.UUID | None = None
    caregiver_id: uuid.UUID | None = None
    date_of_birth: date | None = None
    created_at: datetime


class UserProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    timezone: str | None = Field(default=None, max_length=64)
    date_of_birth: date | None = None


class CaregiverLinkRequest(BaseModel):
    patient_id: uuid.UUID | None = None
    patient_email: EmailStr | None = None
    relationship: str = Field(..., min_length=2, max_length=120)


class CaregiverLinkStatusUpdate(BaseModel):
    status: Literal["accepted", "revoked"]


class CaregiverLinkResponse(BaseModel):
    id: uuid.UUID
    caregiver_id: uuid.UUID
    patient_id: uuid.UUID
    caregiver_name: str | None = None
    caregiver_email: str | None = None
    patient_name: str | None = None
    patient_email: str | None = None
    relationship: str
    status: str
    created_at: datetime


class PatientSummaryResponse(BaseModel):
    patient_id: uuid.UUID
    profile_id: uuid.UUID
    full_name: str
    email: str
    phone: str | None
    timezone: str
    date_of_birth: date | None
    relationship: str | None = None
    link_status: str | None = None
    active_medicines_count: int = 0
    weekly_adherence_percentage: float = 0.0
    missed_today_count: int = 0
