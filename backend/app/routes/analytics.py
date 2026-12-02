"""Analytics and reporting routes."""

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
from app.schemas.analytics import AdherencePeriodPoint, AdherenceSummaryResponse
from app.services import adherence_service

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/daily", response_model=list[AdherencePeriodPoint])
def get_daily_analytics(
    patient_id: uuid.UUID | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return adherence_service.get_adherence_series(db, patient, "daily", start_date, end_date)


@router.get("/weekly", response_model=list[AdherencePeriodPoint])
def get_weekly_analytics(
    patient_id: uuid.UUID | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return adherence_service.get_adherence_series(db, patient, "weekly", start_date, end_date)


@router.get("/monthly", response_model=list[AdherencePeriodPoint])
def get_monthly_analytics(
    patient_id: uuid.UUID | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return adherence_service.get_adherence_series(db, patient, "monthly", start_date, end_date)


@router.get("/adherence", response_model=AdherenceSummaryResponse)
def get_adherence_summary(
    patient_id: uuid.UUID | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return adherence_service.get_adherence_summary(db, patient, start_date=start_date, end_date=end_date)
