"""Caregiver linking and assigned-patient monitoring routes."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import require_caregiver
from app.database import get_db
from app.models.caregiver import Caregiver, CaregiverPatient
from app.models.patient import Patient
from app.models.user import Profile
from app.schemas.user import (
    CaregiverLinkRequest,
    CaregiverLinkResponse,
    PatientSummaryResponse,
)
from app.services.adherence_service import get_adherence_summary
from app.services.notification_service import create_notification_idempotent

router = APIRouter(prefix="/api/caregivers", tags=["Caregivers"])


@router.post("/link-patient", response_model=CaregiverLinkResponse, status_code=status.HTTP_201_CREATED)
def link_patient(
    payload: CaregiverLinkRequest,
    caregiver: Caregiver = Depends(require_caregiver),
    db: Session = Depends(get_db),
):
    if payload.patient_id is None and payload.patient_email is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please provide either patient_email or patient_id.",
        )

    patient: Patient | None = None
    if payload.patient_id is not None:
        patient = (
            db.query(Patient)
            .options(joinedload(Patient.profile))
            .filter(Patient.id == payload.patient_id)
            .first()
        )
    elif payload.patient_email is not None:
        profile = (
            db.query(Profile)
            .filter(Profile.email.ilike(str(payload.patient_email).strip()), Profile.role == "patient")
            .first()
        )
        if profile is not None:
            patient = (
                db.query(Patient)
                .options(joinedload(Patient.profile))
                .filter(Patient.profile_id == profile.id)
                .first()
            )

    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No registered patient account matched the provided information.",
        )

    existing_active = (
        db.query(CaregiverPatient)
        .filter(
            CaregiverPatient.caregiver_id == caregiver.id,
            CaregiverPatient.patient_id == patient.id,
            CaregiverPatient.status.in_(["pending", "accepted"]),
        )
        .first()
    )
    if existing_active is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A {existing_active.status} caregiver link already exists for this patient.",
        )

    link = CaregiverPatient(
        caregiver_id=caregiver.id,
        patient_id=patient.id,
        relationship_label=payload.relationship.strip(),
        status="pending",
    )
    db.add(link)

    if patient.profile is not None and caregiver.profile is not None:
        create_notification_idempotent(
            db,
            recipient=patient.profile,
            reminder_id=None,
            title="New caregiver access request",
            message=(
                f"{caregiver.profile.full_name} ({payload.relationship.strip()}) "
                "requested permission to monitor your medication schedule. "
                "You can approve or decline this request in your Profile settings."
            ),
            notification_type="system",
        )

    db.commit()
    db.refresh(link)
    return CaregiverLinkResponse(
        id=link.id,
        caregiver_id=link.caregiver_id,
        patient_id=link.patient_id,
        caregiver_name=caregiver.profile.full_name if caregiver.profile else None,
        caregiver_email=caregiver.profile.email if caregiver.profile else None,
        patient_name=patient.profile.full_name if patient.profile else None,
        patient_email=patient.profile.email if patient.profile else None,
        relationship=link.relationship_label,
        status=link.status,
        created_at=link.created_at,
    )


@router.get("/patients", response_model=list[PatientSummaryResponse])
def get_caregiver_patients(
    include_pending: bool = True,
    caregiver: Caregiver = Depends(require_caregiver),
    db: Session = Depends(get_db),
):
    statuses = ["accepted", "pending"] if include_pending else ["accepted"]
    links = (
        db.query(CaregiverPatient)
        .options(joinedload(CaregiverPatient.patient).joinedload(Patient.profile))
        .filter(
            CaregiverPatient.caregiver_id == caregiver.id,
            CaregiverPatient.status.in_(statuses),
        )
        .order_by(CaregiverPatient.created_at.desc())
        .all()
    )

    results: list[PatientSummaryResponse] = []
    for link in links:
        patient = link.patient
        if patient is None or patient.profile is None:
            continue
        if link.status == "accepted":
            summary = get_adherence_summary(db, patient)
            active_count = summary.active_medicines_count
            weekly_pct = summary.weekly_adherence_percentage
            missed_today = summary.missed_today
        else:
            # Do not expose medical details before patient accepts the link
            active_count = 0
            weekly_pct = 0.0
            missed_today = 0

        results.append(
            PatientSummaryResponse(
                patient_id=patient.id,
                profile_id=patient.profile_id,
                full_name=patient.profile.full_name,
                email=patient.profile.email,
                phone=patient.profile.phone if link.status == "accepted" else None,
                timezone=patient.profile.timezone,
                date_of_birth=patient.date_of_birth if link.status == "accepted" else None,
                relationship=link.relationship_label,
                link_status=link.status,
                active_medicines_count=active_count,
                weekly_adherence_percentage=weekly_pct,
                missed_today_count=missed_today,
            )
        )
    return results


@router.delete("/link-patient/{patient_id}", status_code=status.HTTP_200_OK)
def unlink_patient(
    patient_id: uuid.UUID,
    caregiver: Caregiver = Depends(require_caregiver),
    db: Session = Depends(get_db),
):
    links = (
        db.query(CaregiverPatient)
        .filter(
            CaregiverPatient.caregiver_id == caregiver.id,
            CaregiverPatient.patient_id == patient_id,
            CaregiverPatient.status.in_(["pending", "accepted"]),
        )
        .all()
    )
    if not links:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Caregiver-patient link not found.")
    for link in links:
        link.status = "revoked"
    db.commit()
    return {"message": "Patient link removed successfully."}
