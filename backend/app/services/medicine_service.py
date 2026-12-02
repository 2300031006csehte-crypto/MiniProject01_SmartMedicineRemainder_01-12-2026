"""Business logic for medicines and prescriptions."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.medicine import Medicine
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.schemas.medicine import MedicineCreate, MedicineUpdate
from app.schemas.prescription import PrescriptionCreate, PrescriptionResponse, PrescriptionUpdate
from app.services.reminder_service import generate_reminders_for_prescription


def list_medicines(
    db: Session,
    patient_id: uuid.UUID,
    search: str | None = None,
    status_filter: str | None = None,
) -> list[Medicine]:
    query = db.query(Medicine).filter(Medicine.patient_id == patient_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(Medicine.name.ilike(pattern))
    if status_filter in ("active", "completed", "paused"):
        query = query.join(Prescription, Prescription.medicine_id == Medicine.id).filter(
            Prescription.status == status_filter
        ).distinct()
    return query.order_by(Medicine.created_at.desc()).all()


def get_medicine_or_404(db: Session, medicine_id: uuid.UUID, patient_id: uuid.UUID) -> Medicine:
    medicine = (
        db.query(Medicine)
        .filter(Medicine.id == medicine_id, Medicine.patient_id == patient_id)
        .first()
    )
    if medicine is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found.")
    return medicine


def create_medicine(db: Session, patient_id: uuid.UUID, payload: MedicineCreate) -> Medicine:
    medicine = Medicine(
        patient_id=patient_id,
        name=payload.name.strip(),
        type=payload.type,
        instructions=payload.instructions.strip(),
    )
    db.add(medicine)
    db.commit()
    db.refresh(medicine)
    return medicine


def update_medicine(
    db: Session,
    medicine_id: uuid.UUID,
    patient_id: uuid.UUID,
    payload: MedicineUpdate,
) -> Medicine:
    medicine = get_medicine_or_404(db, medicine_id, patient_id)
    if payload.name is not None:
        medicine.name = payload.name.strip()
    if payload.type is not None:
        medicine.type = payload.type
    if payload.instructions is not None:
        medicine.instructions = payload.instructions.strip()
    db.commit()
    db.refresh(medicine)
    return medicine


def delete_medicine(db: Session, medicine_id: uuid.UUID, patient_id: uuid.UUID) -> None:
    medicine = get_medicine_or_404(db, medicine_id, patient_id)
    db.delete(medicine)
    db.commit()


def _to_prescription_response(rx: Prescription) -> PrescriptionResponse:
    return PrescriptionResponse(
        id=rx.id,
        patient_id=rx.patient_id,
        medicine_id=rx.medicine_id,
        medicine_name=rx.medicine.name if rx.medicine else "",
        medicine_type=rx.medicine.type if rx.medicine else "tablet",
        medicine_instructions=rx.medicine.instructions if rx.medicine else "",
        dosage=rx.dosage,
        frequency=rx.frequency,
        schedule_type=rx.schedule_type,
        scheduled_times=rx.scheduled_times or [],
        days_of_week=rx.days_of_week or [],
        start_date=rx.start_date,
        end_date=rx.end_date,
        notes=rx.notes,
        status=rx.status,
        created_at=rx.created_at,
        updated_at=rx.updated_at,
    )


def list_prescriptions(
    db: Session,
    patient_id: uuid.UUID,
    status_filter: str | None = None,
) -> list[PrescriptionResponse]:
    query = (
        db.query(Prescription)
        .options(joinedload(Prescription.medicine))
        .filter(Prescription.patient_id == patient_id)
    )
    if status_filter in ("active", "completed", "paused"):
        query = query.filter(Prescription.status == status_filter)
    rows = query.order_by(Prescription.created_at.desc()).all()
    return [_to_prescription_response(rx) for rx in rows]


def get_prescription_or_404(
    db: Session,
    prescription_id: uuid.UUID,
    patient_id: uuid.UUID,
) -> Prescription:
    rx = (
        db.query(Prescription)
        .options(joinedload(Prescription.medicine))
        .filter(Prescription.id == prescription_id, Prescription.patient_id == patient_id)
        .first()
    )
    if rx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found.")
    return rx


def create_prescription(
    db: Session,
    patient: Patient,
    payload: PrescriptionCreate,
) -> PrescriptionResponse:
    medicine = get_medicine_or_404(db, payload.medicine_id, patient.id)
    rx = Prescription(
        patient_id=patient.id,
        medicine_id=medicine.id,
        dosage=payload.dosage.strip(),
        frequency=payload.frequency.strip(),
        schedule_type=payload.schedule_type,
        scheduled_times=payload.scheduled_times,
        days_of_week=payload.days_of_week,
        start_date=payload.start_date,
        end_date=payload.end_date,
        notes=(payload.notes or "").strip(),
        status=payload.status,
    )
    db.add(rx)
    db.flush()

    if rx.status == "active":
        tz_name = patient.profile.timezone if patient.profile else "UTC"
        generate_reminders_for_prescription(db, rx, tz_name=tz_name)

    db.commit()
    db.refresh(rx)
    rx = get_prescription_or_404(db, rx.id, patient.id)
    return _to_prescription_response(rx)


def update_prescription(
    db: Session,
    prescription_id: uuid.UUID,
    patient: Patient,
    payload: PrescriptionUpdate,
) -> PrescriptionResponse:
    rx = get_prescription_or_404(db, prescription_id, patient.id)

    if payload.dosage is not None:
        rx.dosage = payload.dosage.strip()
    if payload.frequency is not None:
        rx.frequency = payload.frequency.strip()
    if payload.schedule_type is not None:
        rx.schedule_type = payload.schedule_type
    if payload.scheduled_times is not None:
        rx.scheduled_times = payload.scheduled_times
    if payload.days_of_week is not None:
        rx.days_of_week = payload.days_of_week
    if payload.start_date is not None:
        rx.start_date = payload.start_date
    if payload.end_date is not None:
        rx.end_date = payload.end_date
    if payload.notes is not None:
        rx.notes = payload.notes.strip()
    if payload.status is not None:
        rx.status = payload.status

    if rx.end_date is not None and rx.end_date < rx.start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="End date must be on or after start date.",
        )

    db.flush()
    if rx.status == "active":
        tz_name = patient.profile.timezone if patient.profile else "UTC"
        generate_reminders_for_prescription(db, rx, tz_name=tz_name)

    db.commit()
    rx = get_prescription_or_404(db, rx.id, patient.id)
    return _to_prescription_response(rx)


def delete_prescription(db: Session, prescription_id: uuid.UUID, patient_id: uuid.UUID) -> None:
    rx = get_prescription_or_404(db, prescription_id, patient_id)
    db.delete(rx)
    db.commit()
