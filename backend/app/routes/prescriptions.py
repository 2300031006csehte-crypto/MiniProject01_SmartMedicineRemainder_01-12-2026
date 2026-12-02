"""Prescription CRUD routes."""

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
from app.schemas.prescription import (
    PrescriptionCreate,
    PrescriptionResponse,
    PrescriptionUpdate,
)
from app.services import medicine_service

router = APIRouter(prefix="/api/prescriptions", tags=["Prescriptions"])


@router.post("", response_model=PrescriptionResponse, status_code=status.HTTP_201_CREATED)
def create_prescription(
    payload: PrescriptionCreate,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return medicine_service.create_prescription(db, patient, payload)


@router.get("", response_model=list[PrescriptionResponse])
def list_prescriptions(
    patient_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return medicine_service.list_prescriptions(db, patient.id, status_filter=status_filter)


@router.get("/{prescription_id}", response_model=PrescriptionResponse)
def get_prescription(
    prescription_id: uuid.UUID,
    patient_id: uuid.UUID | None = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    rx = medicine_service.get_prescription_or_404(db, prescription_id, patient.id)
    return medicine_service._to_prescription_response(rx)


@router.put("/{prescription_id}", response_model=PrescriptionResponse)
def update_prescription(
    prescription_id: uuid.UUID,
    payload: PrescriptionUpdate,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    return medicine_service.update_prescription(db, prescription_id, patient, payload)


@router.delete("/{prescription_id}", status_code=status.HTTP_200_OK)
def delete_prescription(
    prescription_id: uuid.UUID,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    medicine_service.delete_prescription(db, prescription_id, patient.id)
    return {"message": "Prescription deleted successfully."}
