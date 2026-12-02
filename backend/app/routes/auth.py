"""Authentication routes."""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.rate_limit import client_ip, rate_limiter
from app.database import get_db
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResendVerificationRequest,
    SendOtpRequest,
    VerifyOtpRequest,
)
from app.services.auth_service import (
    login_user,
    register_user,
    supabase_auth_client,
    verify_otp_login,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    rate_limiter.check(
        f"auth:register:{client_ip(request)}",
        limit=get_settings().RATE_LIMIT_AUTH_PER_MINUTE,
    )
    return register_user(db, payload)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    rate_limiter.check(
        f"auth:login:{client_ip(request)}",
        limit=get_settings().RATE_LIMIT_AUTH_PER_MINUTE,
    )
    return login_user(db, payload)


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
):
    rate_limiter.check(
        f"auth:forgot:{client_ip(request)}",
        limit=get_settings().RATE_LIMIT_AUTH_PER_MINUTE,
    )
    supabase_auth_client.reset_password_email(str(payload.email))
    return {
        "message": "If an account exists for that email address, a password reset link has been sent."
    }


@router.post("/resend-verification")
def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
):
    rate_limiter.check(
        f"auth:resend:{client_ip(request)}",
        limit=get_settings().RATE_LIMIT_AUTH_PER_MINUTE,
    )
    supabase_auth_client.resend_verification_email(str(payload.email))
    return {
        "message": "Verification email resent. Please check your inbox."
    }


@router.post("/send-otp")
def send_otp(
    payload: SendOtpRequest,
    request: Request,
):
    rate_limiter.check(
        f"auth:otp:{client_ip(request)}",
        limit=get_settings().RATE_LIMIT_AUTH_PER_MINUTE,
    )
    supabase_auth_client.send_email_otp(str(payload.email))
    return {
        "message": "One-time verification code sent to your email."
    }


@router.post("/verify-otp", response_model=AuthResponse)
def verify_otp(
    payload: VerifyOtpRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    rate_limiter.check(
        f"auth:verify_otp:{client_ip(request)}",
        limit=get_settings().RATE_LIMIT_AUTH_PER_MINUTE,
    )
    return verify_otp_login(db, payload)
