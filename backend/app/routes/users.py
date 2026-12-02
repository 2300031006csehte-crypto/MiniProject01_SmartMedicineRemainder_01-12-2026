"""Current user profile routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, get_current_user
from app.database import get_db
from app.schemas.user import UserProfileResponse, UserProfileUpdate

router = APIRouter(prefix="/api/users", tags=["Users"])


def _to_profile_response(current_user: AuthenticatedUser) -> UserProfileResponse:
    p = current_user.profile
    return UserProfileResponse(
        id=p.id,
        full_name=p.full_name,
        email=p.email,
        phone=p.phone,
        role=p.role,  # type: ignore[arg-type]
        timezone=p.timezone,
        patient_id=current_user.patient.id if current_user.patient else None,
        caregiver_id=current_user.caregiver.id if current_user.caregiver else None,
        date_of_birth=current_user.patient.date_of_birth if current_user.patient else None,
        created_at=p.created_at,
    )


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: AuthenticatedUser = Depends(get_current_user)):
    return _to_profile_response(current_user)


@router.put("/me", response_model=UserProfileResponse)
def update_me(
    payload: UserProfileUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if payload.full_name is not None:
        profile.full_name = payload.full_name.strip()
    if payload.phone is not None:
        profile.phone = payload.phone.strip() or None
    if payload.timezone is not None:
        profile.timezone = payload.timezone.strip() or "UTC"

    if current_user.patient is not None and payload.date_of_birth is not None:
        current_user.patient.date_of_birth = payload.date_of_birth

    db.commit()
    db.refresh(profile)
    if current_user.patient is not None:
        db.refresh(current_user.patient)
    return _to_profile_response(current_user)
