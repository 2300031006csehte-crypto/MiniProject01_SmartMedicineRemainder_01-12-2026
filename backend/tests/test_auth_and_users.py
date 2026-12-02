"""Tests for authentication, JWT verification, and profile endpoints."""

import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from tests.conftest import make_jwt


def test_health_check(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_unauthenticated_access_rejected(client: TestClient):
    res = client.get("/api/users/me")
    assert res.status_code == 401


def test_register_and_login_flow(client: TestClient):
    fake_uid = uuid.uuid4()

    with patch("app.services.auth_service.supabase_auth_client.sign_up") as mock_sign_up:
        mock_sign_up.return_value = {
            "user_id": fake_uid,
            "email": "newpatient@example.com",
            "access_token": make_jwt(fake_uid, "newpatient@example.com", "patient"),
            "refresh_token": "ref-123",
            "expires_in": 3600,
        }
        res = client.post(
            "/api/auth/register",
            json={
                "full_name": "Margaret Miller",
                "email": "newpatient@example.com",
                "phone": "555-2211",
                "password": "StrongPassword123!",
                "role": "patient",
                "timezone": "America/New_York",
            },
        )
    assert res.status_code == 201
    body = res.json()
    assert body["user"]["role"] == "patient"
    assert body["access_token"]

    me_res = client.get("/api/users/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Margaret Miller"
    assert me_res.json()["patient_id"] is not None

    with patch("app.services.auth_service.supabase_auth_client.sign_in") as mock_sign_in:
        mock_sign_in.return_value = {
            "user_id": fake_uid,
            "email": "newpatient@example.com",
            "full_name": "Margaret Miller",
            "phone": "555-2211",
            "role": "patient",
            "timezone": "America/New_York",
            "access_token": body["access_token"],
            "refresh_token": "ref-123",
            "expires_in": 3600,
        }
        login_res = client.post(
            "/api/auth/login",
            json={"email": "newpatient@example.com", "password": "StrongPassword123!"},
        )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["email"] == "newpatient@example.com"


def test_update_profile_preserves_role(client: TestClient, patient_user: dict):
    res = client.put(
        "/api/users/me",
        headers=patient_user["headers"],
        json={"full_name": "Eleanor V. Updated", "phone": "555-9999", "role": "caregiver"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["full_name"] == "Eleanor V. Updated"
    assert data["role"] == "patient"


def test_email_verification_resend_otp_and_reset_routes(client: TestClient):
    fake_uid = uuid.uuid4()

    with patch("app.services.auth_service.supabase_auth_client.resend_verification_email") as mock_resend:
        res = client.post("/api/auth/resend-verification", json={"email": "eleanor@example.com"})
    assert res.status_code == 200
    mock_resend.assert_called_once_with("eleanor@example.com")

    with patch("app.services.auth_service.supabase_auth_client.send_email_otp") as mock_otp:
        res_otp = client.post("/api/auth/send-otp", json={"email": "eleanor@example.com"})
    assert res_otp.status_code == 200
    mock_otp.assert_called_once_with("eleanor@example.com")

    with patch("app.services.auth_service.supabase_auth_client.verify_email_otp") as mock_verify:
        mock_verify.return_value = {
            "user_id": fake_uid,
            "email": "otpuser@example.com",
            "full_name": "OTP User",
            "phone": None,
            "role": "patient",
            "timezone": "UTC",
            "access_token": make_jwt(fake_uid, "otpuser@example.com", "patient"),
            "refresh_token": "ref-otp",
            "expires_in": 3600,
        }
        verify_res = client.post(
            "/api/auth/verify-otp",
            json={"email": "otpuser@example.com", "token": "123456", "otp_type": "email"},
        )
    assert verify_res.status_code == 200
    assert verify_res.json()["user"]["email"] == "otpuser@example.com"

    with patch("app.services.auth_service.supabase_auth_client.reset_password_email") as mock_reset:
        reset_res = client.post("/api/auth/forgot-password", json={"email": "eleanor@example.com"})
    assert reset_res.status_code == 200
    mock_reset.assert_called_once_with("eleanor@example.com")


def test_mailpit_unauthenticated_smtp_helper(monkeypatch):
    from unittest.mock import AsyncMock
    from app.config import get_settings
    from app.utils.email import send_email_notification

    monkeypatch.setenv("EMAIL_PROVIDER", "smtp")
    monkeypatch.setenv("SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("SMTP_PORT", "54325")
    monkeypatch.setenv("SMTP_USERNAME", "")
    monkeypatch.setenv("SMTP_PASSWORD", "")
    monkeypatch.setenv("EMAIL_FROM", "noreply@medipal.local")
    monkeypatch.setenv("SMTP_USE_TLS", "false")
    get_settings.cache_clear()

    mock_send = AsyncMock(return_value=({}, "250 OK"))
    with patch("app.services.email_service.aiosmtplib.send", mock_send):
        ok, note = send_email_notification("patient@example.com", "Test Subject", "Test Body")

    assert ok is True
    assert "127.0.0.1:54325" in note
    kwargs = mock_send.call_args.kwargs
    assert kwargs["start_tls"] is False
    assert kwargs["use_tls"] is False
    assert "username" not in kwargs
    assert "password" not in kwargs
    get_settings.cache_clear()
