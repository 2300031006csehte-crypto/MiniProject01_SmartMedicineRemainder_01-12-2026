"""Notification schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class NotificationResponse(BaseModel):
    id: uuid.UUID
    recipient_id: uuid.UUID
    reminder_id: uuid.UUID | None
    title: str
    message: str
    notification_type: str
    delivery_status: str
    read_at: datetime | None
    created_at: datetime


class TestNotificationRequest(BaseModel):
    title: str = Field(default="MediPal Reminder Test", max_length=255)
    message: str = Field(
        default="This is a friendly test alert from MediPal to verify your notifications.",
        max_length=1000,
    )
    send_email: bool = False


class SendEmailRequest(BaseModel):
    recipient: EmailStr
    subject: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1, max_length=10000)

    @field_validator("subject", "message")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace.")
        return cleaned


class SendEmailResponse(BaseModel):
    success: bool
    recipient: str
    subject: str
    detail: str
