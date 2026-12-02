"""Synchronous notification email wrapper delegating to async email_service or Resend API."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

import httpx

from app.config import get_settings
from app.services.email_service import send_email

logger = logging.getLogger(__name__)


def _run_async_coro(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def send_email_notification(to_email: str, subject: str, body_text: str) -> tuple[bool, str]:
    """Send a medication reminder or alert email safely without raising on failure."""
    settings = get_settings()
    if not to_email:
        return False, "Missing recipient email."

    provider = (settings.EMAIL_PROVIDER or "").lower()

    if provider == "resend" and settings.RESEND_API_KEY:
        try:
            response = httpx.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": settings.effective_from_email,
                    "to": [to_email],
                    "subject": subject,
                    "text": body_text,
                },
                timeout=10.0,
            )
            if 200 <= response.status_code < 300:
                return True, "Sent via Resend API."
            logger.warning("Resend returned status %s: %s", response.status_code, response.text)
            return False, f"Resend error {response.status_code}"
        except Exception as exc:
            logger.exception("Failed sending Resend email")
            return False, str(exc)

    if settings.SMTP_HOST:
        html_body = f"<html><body><p>{body_text}</p></body></html>"
        try:
            _run_async_coro(
                send_email(
                    recipient=to_email,
                    subject=subject,
                    html_content=html_body,
                    text_content=body_text,
                    settings=settings,
                )
            )
            return True, f"Sent via SMTP ({settings.SMTP_HOST}:{settings.SMTP_PORT})."
        except Exception as exc:
            logger.warning("Failed sending SMTP email to %s: %s", to_email, exc)
            return False, str(exc)

    logger.info("Email provider not configured; skipping external email to %s", to_email)
    return False, "Email provider not configured (in-app notification recorded)."
