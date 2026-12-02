"""Patient routes and patient-side caregiver link approvals."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_patient,
    resolve_authorized_patient,
)
from app.database import get_db
from app.models.caregiver import Caregiver, CaregiverPatient
from app.models.patient import Patient
from app.schemas.user import (
    CaregiverLinkResponse,
    CaregiverLinkStatusUpdate,
    PatientSummaryResponse,
)
from app.services.adherence_service import get_adherence_summary
from app.services.notification_service import create_notification_idempotent

router = APIRouter(prefix="/api/patients", tags=["Patients"])


def _patient_to_summary(
    db: Session,
    patient: Patient,
    relationship: str | None = None,
    link_status: str | None = None,
) -> PatientSummaryResponse:
    summary = get_adherence_summary(db, patient)
    profile = patient.profile
    return PatientSummaryResponse(
        patient_id=patient.id,
        profile_id=patient.profile_id,
        full_name=profile.full_name if profile else "",
        email=profile.email if profile else "",
        phone=profile.phone if profile else None,
        timezone=profile.timezone if profile else "UTC",
        date_of_birth=patient.date_of_birth,
        relationship=relationship,
        link_status=link_status,
        active_medicines_count=summary.active_medicines_count,
        weekly_adherence_percentage=summary.weekly_adherence_percentage,
        missed_today_count=summary.missed_today,
    )


@router.get("", response_model=list[PatientSummaryResponse])
def list_authorized_patients(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "patient":
        if current_user.patient is None:
            return []
        patient = (
            db.query(Patient)
            .options(joinedload(Patient.profile))
            .filter(Patient.id == current_user.patient.id)
            .first()
        )
        return [_patient_to_summary(db, patient)] if patient else []

    if current_user.role == "caregiver" and current_user.caregiver is not None:
        links = (
            db.query(CaregiverPatient)
            .options(joinedload(CaregiverPatient.patient).joinedload(Patient.profile))
            .filter(
                CaregiverPatient.caregiver_id == current_user.caregiver.id,
                CaregiverPatient.status == "accepted",
            )
            .all()
        )
        return [
            _patient_to_summary(
                db,
                link.patient,
                relationship=link.relationship_label,
                link_status=link.status,
            )
            for link in links
            if link.patient is not None
        ]

    return []


@router.get("/me/caregiver-links", response_model=list[CaregiverLinkResponse])
def list_my_caregiver_links(
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    links = (
        db.query(CaregiverPatient)
        .options(
            joinedload(CaregiverPatient.caregiver).joinedload(Caregiver.profile),
            joinedload(CaregiverPatient.patient).joinedload(Patient.profile),
        )
        .filter(CaregiverPatient.patient_id == patient.id)
        .order_by(CaregiverPatient.created_at.desc())
        .all()
    )
    return [
        CaregiverLinkResponse(
            id=link.id,
            caregiver_id=link.caregiver_id,
            patient_id=link.patient_id,
            caregiver_name=link.caregiver.profile.full_name if link.caregiver and link.caregiver.profile else None,
            caregiver_email=link.caregiver.profile.email if link.caregiver and link.caregiver.profile else None,
            patient_name=link.patient.profile.full_name if link.patient and link.patient.profile else None,
            patient_email=link.patient.profile.email if link.patient and link.patient.profile else None,
            relationship=link.relationship_label,
            status=link.status,
            created_at=link.created_at,
        )
        for link in links
    ]


@router.put("/me/caregiver-links/{link_id}", response_model=CaregiverLinkResponse)
def respond_to_caregiver_link(
    link_id: uuid.UUID,
    payload: CaregiverLinkStatusUpdate,
    patient: Patient = Depends(require_patient),
    db: Session = Depends(get_db),
):
    link = (
        db.query(CaregiverPatient)
        .options(
            joinedload(CaregiverPatient.caregiver).joinedload(Caregiver.profile),
            joinedload(CaregiverPatient.patient).joinedload(Patient.profile),
        )
        .filter(CaregiverPatient.id == link_id, CaregiverPatient.patient_id == patient.id)
        .first()
    )
    if link is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Caregiver link request not found.")

    link.status = payload.status
    if link.caregiver and link.caregiver.profile and link.patient and link.patient.profile:
        action_word = "accepted" if payload.status == "accepted" else "revoked"
        create_notification_idempotent(
            db,
            recipient=link.caregiver.profile,
            reminder_id=None,
            title=f"Caregiver access {action_word}",
            message=f"{link.patient.profile.full_name} has {action_word} your caregiver monitoring request.",
            notification_type="system",
        )
    db.commit()
    db.refresh(link)
    return CaregiverLinkResponse(
        id=link.id,
        caregiver_id=link.caregiver_id,
        patient_id=link.patient_id,
        caregiver_name=link.caregiver.profile.full_name if link.caregiver and link.caregiver.profile else None,
        caregiver_email=link.caregiver.profile.email if link.caregiver and link.caregiver.profile else None,
        patient_name=link.patient.profile.full_name if link.patient and link.patient.profile else None,
        patient_email=link.patient.profile.email if link.patient and link.patient.profile else None,
        relationship=link.relationship_label,
        status=link.status,
        created_at=link.created_at,
    )


@router.get("/{patient_id}", response_model=PatientSummaryResponse)
def get_patient_detail(
    patient_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    patient = (
        db.query(Patient)
        .options(joinedload(Patient.profile))
        .filter(Patient.id == patient.id)
        .first()
    )
    assert patient is not None

    relationship_label = None
    link_status = None
    if current_user.role == "caregiver" and current_user.caregiver is not None:
        link = (
            db.query(CaregiverPatient)
            .filter(
                CaregiverPatient.caregiver_id == current_user.caregiver.id,
                CaregiverPatient.patient_id == patient.id,
                CaregiverPatient.status == "accepted",
            )
            .first()
        )
        if link:
            relationship_label = link.relationship_label
            link_status = link.status

    return _patient_to_summary(db, patient, relationship=relationship_label, link_status=link_status)
