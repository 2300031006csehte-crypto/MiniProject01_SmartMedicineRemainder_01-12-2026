"""FastAPI dependencies for authentication and role-based authorization."""

import uuid
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_supabase_jwt
from app.database import get_db
from app.models.caregiver import Caregiver, CaregiverPatient
from app.models.patient import Patient
from app.models.user import Profile

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthenticatedUser:
    profile: Profile
    patient: Patient | None
    caregiver: Caregiver | None

    @property
    def id(self) -> uuid.UUID:
        return self.profile.id

    @property
    def role(self) -> str:
        return self.profile.role


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthenticatedUser:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_supabase_jwt(credentials.credentials)
    user_id = uuid.UUID(str(payload["sub"]))

    profile = db.query(Profile).filter(Profile.id == user_id).first()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User profile not found. Please complete registration.",
        )

    patient = db.query(Patient).filter(Patient.profile_id == profile.id).first()
    caregiver = db.query(Caregiver).filter(Caregiver.profile_id == profile.id).first()

    return AuthenticatedUser(profile=profile, patient=patient, caregiver=caregiver)


def require_patient(current_user: AuthenticatedUser = Depends(get_current_user)) -> Patient:
    if current_user.role != "patient" or current_user.patient is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only patient accounts can perform this action.",
        )
    return current_user.patient


def require_caregiver(current_user: AuthenticatedUser = Depends(get_current_user)) -> Caregiver:
    if current_user.role != "caregiver" or current_user.caregiver is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only caregiver accounts can perform this action.",
        )
    return current_user.caregiver


def resolve_authorized_patient(
    db: Session,
    current_user: AuthenticatedUser,
    patient_id: uuid.UUID | None = None,
    require_write: bool = False,
) -> Patient:
    """Resolve and verify access to a patient record.

    - Patients can read/write only their own patient record.
    - Caregivers can read only patients with an 'accepted' CaregiverPatient link.
    """
    if current_user.role == "patient":
        if current_user.patient is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Patient record missing.")
        if patient_id is not None and patient_id != current_user.patient.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access another patient's records.",
            )
        return current_user.patient

    if current_user.role == "caregiver":
        if require_write:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Caregivers have read-only monitoring access to patient medication records.",
            )
        if current_user.caregiver is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Caregiver record missing.")
        if patient_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="patient_id query parameter is required for caregiver access.",
            )
        link = (
            db.query(CaregiverPatient)
            .filter(
                CaregiverPatient.caregiver_id == current_user.caregiver.id,
                CaregiverPatient.patient_id == patient_id,
                CaregiverPatient.status == "accepted",
            )
            .first()
        )
        if link is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have accepted caregiver access for this patient.",
            )
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if patient is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
        return patient

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized role.")
