"""Reminder scheduling and intake action routes."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_patient,
    resolve_authorized_patient,
)
from app.database import get_db
from app.models.patient import Patient
from app.schemas.reminder import (
    ReminderActionRequest,
    ReminderCreate,
    ReminderResponse,
    ReminderSnoozeRequest,
    ReminderUpdate,
)
from app.services import reminder_service

router = APIRouter(prefix="/api/reminders", tags=["Reminders"])


@router.post("", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: ReminderCreate,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return reminder_service.create_manual_reminder(db, patient.id, payload)


@router.get("", response_model=list[ReminderResponse])
def list_reminders(
    patient_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return reminder_service.list_reminders(
        db,
        patient.id,
        status_filter=status_filter,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/today", response_model=list[ReminderResponse])
def get_today_reminders(
    patient_id: uuid.UUID | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return reminder_service.list_today_reminders(db, patient)


@router.get("/upcoming", response_model=list[ReminderResponse])
def get_upcoming_reminders(
    patient_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return reminder_service.list_upcoming_reminders(db, patient.id, limit=limit)


@router.put("/{reminder_id}", response_model=ReminderResponse)
def update_reminder(
    reminder_id: uuid.UUID,
    payload: ReminderUpdate,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return reminder_service.update_reminder(db, reminder_id, patient.id, payload)


@router.post("/{reminder_id}/taken", response_model=ReminderResponse)
def mark_reminder_taken(
    reminder_id: uuid.UUID,
    payload: ReminderActionRequest | None = None,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return reminder_service.record_reminder_action(
        db,
        reminder_id,
        patient.id,
        action="taken",
        notes=payload.notes if payload else "",
    )


@router.post("/{reminder_id}/snooze", response_model=ReminderResponse)
def snooze_reminder(
    reminder_id: uuid.UUID,
    payload: ReminderSnoozeRequest | None = None,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return reminder_service.record_reminder_action(
        db,
        reminder_id,
        patient.id,
        action="snoozed",
        notes=payload.notes if payload else "",
        snooze_minutes=payload.snooze_minutes if payload else 15,
    )


@router.post("/{reminder_id}/skip", response_model=ReminderResponse)
def skip_reminder(
    reminder_id: uuid.UUID,
    payload: ReminderActionRequest | None = None,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return reminder_service.record_reminder_action(
        db,
        reminder_id,
        patient.id,
        action="skipped",
        notes=payload.notes if payload else "",
    )
