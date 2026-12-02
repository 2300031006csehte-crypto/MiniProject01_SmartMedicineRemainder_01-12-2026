"""Medication intake history routes."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
    resolve_authorized_patient,
)
from app.database import get_db
from app.schemas.reminder import MedicationLogResponse
from app.services import reminder_service

router = APIRouter(prefix="/api/history", tags=["History"])


@router.get("", response_model=list[MedicationLogResponse])
def get_history(
    patient_id: uuid.UUID | None = Query(default=None),
    action: str | None = Query(default=None),
    search: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return reminder_service.list_medication_history(
        db,
        patient.id,
        action_filter=action,
        search=search,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset,
    )
