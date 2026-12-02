"""Authentication service integrating Supabase Auth and local PostgreSQL profile provisioning."""

import uuid
from dataclasses import dataclass

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.caregiver import Caregiver
from app.models.patient import Patient
from app.models.user import Profile
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    VerifyOtpRequest,
)


@dataclass
class SupabaseAuthClient:
    """Thin wrapper around Supabase GoTrue Auth API using the official supabase-py client."""

    def _get_client(self):
        settings = get_settings()
        if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase authentication is not configured on the server.",
            )
        from supabase import create_client

        return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)

    def sign_up(self, payload: RegisterRequest) -> dict:
        settings = get_settings()
        client = self._get_client()
        email_redirect_to = f"{settings.FRONTEND_URL.rstrip('/')}/login"
        try:
            response = client.auth.sign_up(
                {
                    "email": str(payload.email),
                    "password": payload.password,
                    "options": {
                        "email_redirect_to": email_redirect_to,
                        "data": {
                            "full_name": payload.full_name,
                            "phone": payload.phone,
                            "role": payload.role,
                            "timezone": payload.timezone,
                        },
                    },
                }
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Registration failed: {exc}",
            ) from exc

        if not response or not response.user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Registration could not be completed. Please verify your email and try again.",
            )

        session = response.session
        return {
            "user_id": uuid.UUID(str(response.user.id)),
            "email": response.user.email or str(payload.email),
            "access_token": session.access_token if session else None,
            "refresh_token": session.refresh_token if session else None,
            "expires_in": session.expires_in if session else None,
        }

    def sign_in(self, payload: LoginRequest) -> dict:
        client = self._get_client()
        try:
            response = client.auth.sign_in_with_password(
                {
                    "email": str(payload.email),
                    "password": payload.password,
                }
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password.",
            ) from exc

        if not response or not response.user or not response.session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to sign in. Please verify your email or credentials.",
            )

        meta = response.user.user_metadata or {}
        return {
            "user_id": uuid.UUID(str(response.user.id)),
            "email": response.user.email or str(payload.email),
            "full_name": meta.get("full_name") or str(payload.email).split("@")[0],
            "phone": meta.get("phone"),
            "role": meta.get("role") if meta.get("role") in ("patient", "caregiver") else "patient",
            "timezone": meta.get("timezone") or "UTC",
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "expires_in": response.session.expires_in,
        }

    def reset_password_email(self, email: str) -> None:
        settings = get_settings()
        client = self._get_client()
        redirect_to = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password"
        try:
            client.auth.reset_password_for_email(
                email,
                options={"redirect_to": redirect_to},
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not send password reset email: {exc}",
            ) from exc

    def resend_verification_email(self, email: str) -> None:
        settings = get_settings()
        client = self._get_client()
        email_redirect_to = f"{settings.FRONTEND_URL.rstrip('/')}/login"
        try:
            client.auth.resend(
                {
                    "type": "signup",
                    "email": email,
                    "options": {"email_redirect_to": email_redirect_to},
                }
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not resend verification email: {exc}",
            ) from exc

    def send_email_otp(self, email: str) -> None:
        settings = get_settings()
        client = self._get_client()
        email_redirect_to = f"{settings.FRONTEND_URL.rstrip('/')}/login"
        try:
            client.auth.sign_in_with_otp(
                {
                    "email": email,
                    "options": {
                        "should_create_user": False,
                        "email_redirect_to": email_redirect_to,
                    },
                }
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not send OTP email: {exc}",
            ) from exc

    def verify_email_otp(self, payload: VerifyOtpRequest) -> dict:
        client = self._get_client()
        try:
            response = client.auth.verify_otp(
                {
                    "email": str(payload.email),
                    "token": payload.token.strip(),
                    "type": payload.otp_type,
                }
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"OTP verification failed: {exc}",
            ) from exc

        if not response or not response.user or not response.session:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP code.",
            )

        meta = response.user.user_metadata or {}
        return {
            "user_id": uuid.UUID(str(response.user.id)),
            "email": response.user.email or str(payload.email),
            "full_name": meta.get("full_name") or str(payload.email).split("@")[0],
            "phone": meta.get("phone"),
            "role": meta.get("role") if meta.get("role") in ("patient", "caregiver") else "patient",
            "timezone": meta.get("timezone") or "UTC",
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "expires_in": response.session.expires_in,
        }


supabase_auth_client = SupabaseAuthClient()


def provision_user_records(
    db: Session,
    *,
    user_id: uuid.UUID,
    email: str,
    full_name: str,
    phone: str | None,
    role: str,
    timezone: str = "UTC",
) -> Profile:
    """Create or fetch profile + patient/caregiver row inside a transaction."""
    safe_role = role if role in ("patient", "caregiver") else "patient"
    profile = db.query(Profile).filter(Profile.id == user_id).first()
    if profile is None:
        profile = Profile(
            id=user_id,
            full_name=full_name,
            email=email,
            phone=phone,
            role=safe_role,
            timezone=timezone or "UTC",
        )
        db.add(profile)
        db.flush()

    if profile.role == "caregiver":
        if db.query(Caregiver).filter(Caregiver.profile_id == profile.id).first() is None:
            db.add(Caregiver(profile_id=profile.id))
    else:
        if db.query(Patient).filter(Patient.profile_id == profile.id).first() is None:
            db.add(Patient(profile_id=profile.id))

    db.commit()
    db.refresh(profile)
    return profile


def register_user(db: Session, payload: RegisterRequest) -> AuthResponse:
    auth_result = supabase_auth_client.sign_up(payload)
    profile = provision_user_records(
        db,
        user_id=auth_result["user_id"],
        email=auth_result["email"],
        full_name=payload.full_name,
        phone=payload.phone,
        role=payload.role,
        timezone=payload.timezone,
    )
    requires_confirmation = auth_result["access_token"] is None
    message = (
        "Account created! Please check your email to confirm your address before signing in."
        if requires_confirmation
        else "Registration successful. Welcome to MediPal!"
    )
    return AuthResponse(
        access_token=auth_result["access_token"],
        refresh_token=auth_result["refresh_token"],
        expires_in=auth_result["expires_in"],
        requires_email_confirmation=requires_confirmation,
        message=message,
        user={
            "id": str(profile.id),
            "full_name": profile.full_name,
            "email": profile.email,
            "role": profile.role,
            "timezone": profile.timezone,
        },
    )


def login_user(db: Session, payload: LoginRequest) -> AuthResponse:
    auth_result = supabase_auth_client.sign_in(payload)
    profile = provision_user_records(
        db,
        user_id=auth_result["user_id"],
        email=auth_result["email"],
        full_name=auth_result["full_name"],
        phone=auth_result["phone"],
        role=auth_result["role"],
        timezone=auth_result["timezone"],
    )
    return AuthResponse(
        access_token=auth_result["access_token"],
        refresh_token=auth_result["refresh_token"],
        expires_in=auth_result["expires_in"],
        requires_email_confirmation=False,
        message="Signed in successfully.",
        user={
            "id": str(profile.id),
            "full_name": profile.full_name,
            "email": profile.email,
            "role": profile.role,
            "timezone": profile.timezone,
        },
    )


def verify_otp_login(db: Session, payload: VerifyOtpRequest) -> AuthResponse:
    auth_result = supabase_auth_client.verify_email_otp(payload)
    profile = provision_user_records(
        db,
        user_id=auth_result["user_id"],
        email=auth_result["email"],
        full_name=auth_result["full_name"],
        phone=auth_result["phone"],
        role=auth_result["role"],
        timezone=auth_result["timezone"],
    )
    return AuthResponse(
        access_token=auth_result["access_token"],
        refresh_token=auth_result["refresh_token"],
        expires_in=auth_result["expires_in"],
        requires_email_confirmation=False,
        message="Email verified and signed in successfully.",
        user={
            "id": str(profile.id),
            "full_name": profile.full_name,
            "email": profile.email,
            "role": profile.role,
            "timezone": profile.timezone,
        },
    )
