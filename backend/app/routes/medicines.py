"""Medicine CRUD routes."""

import uuid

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
from app.schemas.medicine import MedicineCreate, MedicineResponse, MedicineUpdate
from app.services import medicine_service

router = APIRouter(prefix="/api/medicines", tags=["Medicines"])


@router.post("", response_model=MedicineResponse, status_code=status.HTTP_201_CREATED)
def create_medicine(
    payload: MedicineCreate,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return medicine_service.create_medicine(db, patient.id, payload)


@router.get("", response_model=list[MedicineResponse])
def list_medicines(
    patient_id: uuid.UUID | None = Query(default=None),
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return medicine_service.list_medicines(db, patient.id, search=search, status_filter=status_filter)


@router.get("/{medicine_id}", response_model=MedicineResponse)
def get_medicine(
    medicine_id: uuid.UUID,
    patient_id: uuid.UUID | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return medicine_service.get_medicine_or_404(db, medicine_id, patient.id)


@router.put("/{medicine_id}", response_model=MedicineResponse)
def update_medicine(
    medicine_id: uuid.UUID,
    payload: MedicineUpdate,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return medicine_service.update_medicine(db, medicine_id, patient.id, payload)


@router.delete("/{medicine_id}", status_code=status.HTTP_200_OK)
def delete_medicine(
    medicine_id: uuid.UUID,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    medicine_service.delete_medicine(db, medicine_id, patient.id)
    return {"message": "Medicine deleted successfully."}
