"""Tests for asynchronous Gmail/Mailpit/Resend email_service."""

from unittest.mock import AsyncMock, MagicMock, patch

import aiosmtplib
import pytest

from app.config import Settings
from app.services.email_service import (
    EmailConfigurationError,
    EmailDeliveryError,
    build_email_message,
    check_smtp_connection,
    send_bulk_emails,
    send_email,
)


def make_gmail_settings(**overrides) -> Settings:
    defaults = {
        "EMAIL_PROVIDER": "smtp",
        "SMTP_HOST": "smtp.gmail.com",
        "SMTP_PORT": 587,
        "SMTP_USERNAME": "sender@gmail.com",
        "SMTP_PASSWORD": "abcd efgh ijkl mnop",
        "EMAIL_FROM": "sender@gmail.com",
        "EMAIL_FROM_NAME": "MediPal",
        "SMTP_USE_TLS": True,
        "SMTP_TIMEOUT_SECONDS": 20,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_build_email_message_includes_html_and_plaintext_fallback():
    cfg = make_gmail_settings()
    msg = build_email_message(
        recipient="patient@gmail.com",
        subject="MediPal Test",
        html_content="<h2>Hello</h2><p>Take your medicine.</p>",
        settings=cfg,
    )
    assert msg["To"] == "patient@gmail.com"
    assert msg["From"] == "MediPal <sender@gmail.com>"
    assert msg.is_multipart()
    plain = msg.get_body(preferencelist=("plain",)).get_content()
    html = msg.get_body(preferencelist=("html",)).get_content()
    assert "Hello" in plain
    assert "Take your medicine." in plain
    assert "<h2>Hello</h2>" in html


def test_send_email_starttls_port_587_never_combines_implicit_tls():
    import asyncio

    cfg = make_gmail_settings(SMTP_PORT=587, SMTP_USE_TLS=True)
    mock_send = AsyncMock(return_value=({}, "250 2.0.0 OK"))

    with patch("app.services.email_service.aiosmtplib.send", mock_send):
        ok = asyncio.run(
            send_email(
                recipient="pradeepthipathuri8@gmail.com",
                subject="Test",
                html_content="<p>Hello</p>",
                settings=cfg,
            )
        )

    assert ok is True
    kwargs = mock_send.call_args.kwargs
    assert kwargs["port"] == 587
    assert kwargs["start_tls"] is True
    assert kwargs["use_tls"] is False
    # Space-separated App Password normalized cleanly
    assert kwargs["password"] == "abcdefghijklmnop"


def test_send_email_ssl_port_465_uses_implicit_tls_only():
    import asyncio

    cfg = make_gmail_settings(SMTP_PORT=465, SMTP_USE_TLS=True)
    mock_send = AsyncMock(return_value=({}, "250 2.0.0 OK"))

    with patch("app.services.email_service.aiosmtplib.send", mock_send):
        ok = asyncio.run(
            send_email(
                recipient="pradeepthipathuri8@gmail.com",
                subject="Test 465",
                html_content="<p>Hello</p>",
                settings=cfg,
            )
        )

    assert ok is True
    kwargs = mock_send.call_args.kwargs
    assert kwargs["port"] == 465
    assert kwargs["use_tls"] is True
    assert kwargs["start_tls"] is False


def test_send_email_rejects_placeholder_credentials_and_invalid_recipient():
    import asyncio

    bad_cfg = make_gmail_settings(SMTP_USERNAME="yourgmail@gmail.com")
    with pytest.raises(EmailConfigurationError):
        asyncio.run(
            send_email(
                recipient="pradeepthipathuri8@gmail.com",
                subject="Test",
                html_content="<p>Hello</p>",
                settings=bad_cfg,
            )
        )

    good_cfg = make_gmail_settings()
    with pytest.raises(ValueError):
        asyncio.run(
            send_email(
                recipient="not-an-email",
                subject="Test",
                html_content="<p>Hello</p>",
                settings=good_cfg,
            )
        )


def test_send_bulk_emails_sends_individually_and_handles_smtp_eof_failure():
    import asyncio

    cfg = make_gmail_settings()
    recipients = [
        "pradeepthipathuri8@gmail.com",
        "2300031006csehte@gmail.com",
        "pradeepthipathuri1@gmail.com",
    ]
    mock_send = AsyncMock(
        side_effect=[
            ({}, "250 OK"),
            aiosmtplib.SMTPServerDisconnected("Unexpected EOF received"),
            aiosmtplib.SMTPServerDisconnected("Unexpected EOF received"),
            ({}, "250 OK"),
        ]
    )

    with patch("app.services.email_service.aiosmtplib.send", mock_send):
        results = asyncio.run(
            send_bulk_emails(
                recipients=recipients,
                subject="MediPal Bulk Test",
                html_content="<p>Reminder</p>",
                settings=cfg,
            )
        )

    assert len(results) == 3
    assert results[0].success is True
    assert results[1].success is False
    assert "Unexpected EOF" in results[1].detail
    assert results[2].success is True
    # Ensure each email had a single recipient in To:
    for call in mock_send.call_args_list:
        msg = call.args[0]
        assert "," not in msg["To"]


def test_check_smtp_connection_reports_auth_error_cleanly():
    import asyncio

    cfg = make_gmail_settings()
    mock_smtp = MagicMock()
    mock_smtp.is_connected = True
    mock_smtp.connect = AsyncMock()
    mock_smtp.ehlo = AsyncMock(return_value=(250, "smtp.gmail.com"))
    mock_smtp.esmtp_extensions = {"auth": "PLAIN LOGIN"}
    mock_smtp.login = AsyncMock(side_effect=aiosmtplib.SMTPAuthenticationError(535, "Username and Password not accepted"))
    mock_smtp.quit = AsyncMock()

    with patch("app.services.email_service.aiosmtplib.SMTP", return_value=mock_smtp):
        diag = asyncio.run(check_smtp_connection(verify_auth=True, settings=cfg))

    assert diag["ok"] is False
    assert diag["stage"] == "auth"
    assert "535" in diag["detail"]


def test_send_email_retries_once_on_transient_unexpected_eof():
    import asyncio

    cfg = make_gmail_settings()
    mock_send = AsyncMock(
        side_effect=[
            aiosmtplib.SMTPServerDisconnected("Unexpected EOF received"),
            ({}, "250 2.0.0 OK"),
        ]
    )

    with patch("app.services.email_service.aiosmtplib.send", mock_send):
        ok = asyncio.run(
            send_email(
                recipient="pradeepthipathuri8@gmail.com",
                subject="Retry Test",
                html_content="<p>Hello</p>",
                settings=cfg,
            )
        )

    assert ok is True
    assert mock_send.call_count == 2


@pytest.mark.parametrize(
    "recipient_addr",
    [
        "patient@gmail.com",
        "caregiver@outlook.com",
        "family@yahoo.com",
        "student@university.edu",
        "doctor@clinic.org",
    ],
)
def test_api_send_email_accepts_any_valid_domain(client, patient_user, recipient_addr):
    cfg = make_gmail_settings()
    mock_send = AsyncMock(return_value=({}, "250 2.0.0 OK"))

    with (
        patch("app.services.email_service.get_settings", return_value=cfg),
        patch("app.services.email_service.aiosmtplib.send", mock_send),
    ):
        res = client.post(
            "/api/notifications/send-email",
            headers=patient_user["headers"],
            json={
                "recipient": recipient_addr,
                "subject": "Medicine Reminder",
                "message": "Please take your 8:00 PM dose.",
            },
        )

    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["recipient"] == recipient_addr
    assert body["subject"] == "Medicine Reminder"
    assert "abcd" not in res.text


def test_api_send_email_validation_auth_and_error_handling(client, patient_user):
    # Requires authentication
    unauth = client.post(
        "/api/notifications/send-email",
        json={"recipient": "someone@outlook.com", "subject": "Hi", "message": "Hello"},
    )
    assert unauth.status_code == 401

    # Invalid recipient rejected cleanly
    invalid = client.post(
        "/api/notifications/send-email",
        headers=patient_user["headers"],
        json={"recipient": "invalid-email", "subject": "Hi", "message": "Hello"},
    )
    assert invalid.status_code == 422

    # SMTP auth failure handled gracefully without leaking App Password
    cfg = make_gmail_settings(SMTP_PASSWORD="supersecretapppw")
    mock_fail = AsyncMock(
        side_effect=aiosmtplib.SMTPAuthenticationError(535, "Bad credentials")
    )
    with (
        patch("app.services.email_service.get_settings", return_value=cfg),
        patch("app.services.email_service.aiosmtplib.send", mock_fail),
    ):
        fail_res = client.post(
            "/api/notifications/send-email",
            headers=patient_user["headers"],
            json={"recipient": "user@yahoo.com", "subject": "Hi", "message": "Hello"},
        )

    assert fail_res.status_code == 502
    assert "supersecretapppw" not in fail_res.text
    assert "authentication failed" in fail_res.json()["detail"].lower()
