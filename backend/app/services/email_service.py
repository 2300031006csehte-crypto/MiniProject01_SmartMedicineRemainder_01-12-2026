"""Asynchronous email service for MediPal using aiosmtplib and central Settings."""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from email.message import EmailMessage
from html import unescape
from typing import Iterable

import aiosmtplib
from email_validator import EmailNotValidError, validate_email

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\n{3,}")


class EmailConfigurationError(RuntimeError):
    """Raised when SMTP configuration is incomplete or contains placeholders."""


class EmailDeliveryError(RuntimeError):
    """Raised when an email fails SMTP delivery."""


@dataclass
class BulkEmailResult:
    recipient: str
    success: bool
    detail: str


def _html_to_plain_text(html_content: str) -> str:
    """Create a clean plain-text fallback from HTML content."""
    text = re.sub(r"</(p|div|h[1-6]|li|tr|br)\s*>", "\n", html_content, flags=re.IGNORECASE)
    text = _TAG_RE.sub("", text)
    text = unescape(text)
    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return _WHITESPACE_RE.sub("\n\n", cleaned).strip() or "Please view this email in an HTML-compatible client."


def _is_placeholder(value: str) -> bool:
    if not value:
        return True
    lower = value.strip().lower()
    return any(tok in lower for tok in ("your_", "your-", "yourgmail", "<your", "placeholder"))


def _resolve_tls_flags(settings: Settings) -> tuple[bool, bool]:
    """Return mutually exclusive (use_tls, start_tls) flags for aiosmtplib.

    - Port 465 uses implicit SSL/TLS (`use_tls=True, start_tls=False`).
    - Port 587 (when SMTP_USE_TLS is true) uses STARTTLS (`use_tls=False, start_tls=True`).
    - Local Mailpit (SMTP_USE_TLS=False on non-465 port) uses plain SMTP (`False, False`).
    """
    if settings.SMTP_PORT == 465:
        if not settings.SMTP_USE_TLS:
            return False, False
        return True, False
    if settings.SMTP_USE_TLS:
        return False, True
    return False, False


def _normalize_smtp_credentials(settings: Settings) -> tuple[str | None, str | None]:
    username = (settings.SMTP_USERNAME or "").strip() or None
    password = settings.SMTP_PASSWORD or ""

    if settings.SMTP_HOST.strip().lower() == "smtp.gmail.com" and password:
        # Google App Passwords are often copied as 4 groups separated by spaces
        compact = "".join(password.split())
        if len(compact) == 16 and compact.isalpha():
            password = compact

    return username, password or None


def _validate_recipient_email(raw_email: str) -> str:
    if not isinstance(raw_email, str) or not raw_email.strip():
        raise ValueError("Recipient email address is required.")
    try:
        info = validate_email(raw_email.strip(), check_deliverability=False)
        return info.normalized
    except EmailNotValidError as exc:
        raise ValueError(f"Invalid recipient email '{raw_email}': {exc}") from exc


def _validate_smtp_settings(settings: Settings, require_auth_for_gmail: bool = True) -> None:
    host = (settings.SMTP_HOST or "").strip()
    if not host or _is_placeholder(host):
        raise EmailConfigurationError("SMTP_HOST is not configured.")

    if settings.SMTP_PORT not in (25, 465, 587, 1025, 2525, 54325) and not (1 <= settings.SMTP_PORT <= 65535):
        raise EmailConfigurationError(f"Invalid SMTP_PORT: {settings.SMTP_PORT}")

    if host.lower() == "smtp.gmail.com" and require_auth_for_gmail:
        if _is_placeholder(settings.SMTP_USERNAME):
            raise EmailConfigurationError(
                "SMTP_USERNAME is missing or still a placeholder. Set it to your Gmail address."
            )
        if _is_placeholder(settings.SMTP_PASSWORD):
            raise EmailConfigurationError(
                "SMTP_PASSWORD is missing or still a placeholder. Set it to your 16-character Google App Password."
            )

    if not settings.effective_from_email or _is_placeholder(settings.effective_from_email):
        raise EmailConfigurationError("EMAIL_FROM / SMTP_FROM_EMAIL is missing or still a placeholder.")


def build_email_message(
    *,
    recipient: str,
    subject: str,
    html_content: str,
    text_content: str | None = None,
    settings: Settings | None = None,
) -> EmailMessage:
    cfg = settings or get_settings()
    normalized_recipient = _validate_recipient_email(recipient)

    clean_subject = (subject or "").strip()
    if not clean_subject:
        raise ValueError("Email subject cannot be empty.")

    clean_html = (html_content or "").strip()
    if not clean_html and not (text_content or "").strip():
        raise ValueError("Email body content cannot be empty.")

    plain_body = (text_content or "").strip() or _html_to_plain_text(clean_html)

    msg = EmailMessage()
    msg["From"] = cfg.effective_from_header or cfg.effective_from_email
    msg["To"] = normalized_recipient
    msg["Subject"] = clean_subject
    msg.set_content(plain_body)

    if clean_html:
        msg.add_alternative(clean_html, subtype="html")

    return msg


async def check_smtp_connection(
    *,
    verify_auth: bool = False,
    settings: Settings | None = None,
) -> dict:
    """Run non-destructive SMTP connectivity, TLS handshake, and optional auth check.

    Does NOT send any emails. Safe to run in diagnostics.
    """
    cfg = settings or get_settings()
    host = (cfg.SMTP_HOST or "").strip()
    if not host:
        return {"ok": False, "stage": "config", "detail": "SMTP_HOST is empty."}

    use_tls, start_tls = _resolve_tls_flags(cfg)
    username, password = _normalize_smtp_credentials(cfg)

    smtp = aiosmtplib.SMTP(
        hostname=host,
        port=cfg.SMTP_PORT,
        use_tls=use_tls,
        start_tls=start_tls,
        timeout=cfg.SMTP_TIMEOUT_SECONDS,
    )

    try:
        await smtp.connect()
        ehlo_code, ehlo_msg = await smtp.ehlo()
        extensions = sorted(smtp.esmtp_extensions.keys())

        auth_status = "skipped"
        if verify_auth:
            if not username or not password:
                return {
                    "ok": False,
                    "stage": "auth",
                    "host": host,
                    "port": cfg.SMTP_PORT,
                    "use_tls": use_tls,
                    "start_tls": start_tls,
                    "ehlo_code": ehlo_code,
                    "extensions": extensions,
                    "detail": "SMTP_USERNAME or SMTP_PASSWORD not set for authentication check.",
                }
            await smtp.login(username, password)
            auth_status = "authenticated"

        await smtp.quit()
        return {
            "ok": True,
            "host": host,
            "port": cfg.SMTP_PORT,
            "use_tls": use_tls,
            "start_tls": start_tls,
            "ehlo_code": ehlo_code,
            "ehlo_banner": ehlo_msg.splitlines()[0] if ehlo_msg else "",
            "extensions": extensions,
            "auth_status": auth_status,
        }
    except aiosmtplib.SMTPAuthenticationError as exc:
        logger.warning("SMTP authentication failed for %s:%s (%s)", host, cfg.SMTP_PORT, exc.code)
        return {
            "ok": False,
            "stage": "auth",
            "host": host,
            "port": cfg.SMTP_PORT,
            "use_tls": use_tls,
            "start_tls": start_tls,
            "detail": f"Authentication rejected ({exc.code}). Verify Gmail address and 16-char Google App Password.",
        }
    except (aiosmtplib.SMTPException, OSError, TimeoutError) as exc:
        logger.warning("SMTP diagnostic failed for %s:%s: %s", host, cfg.SMTP_PORT, exc)
        return {
            "ok": False,
            "stage": "connect_or_tls",
            "host": host,
            "port": cfg.SMTP_PORT,
            "use_tls": use_tls,
            "start_tls": start_tls,
            "detail": f"{type(exc).__name__}: {exc}",
        }
    finally:
        if smtp.is_connected:
            try:
                smtp.close()
            except Exception:
                pass


async def send_email(
    recipient: str,
    subject: str,
    html_content: str,
    text_content: str | None = None,
    *,
    settings: Settings | None = None,
) -> bool:
    """Validate inputs and send a single HTML + plain-text email asynchronously via aiosmtplib."""
    cfg = settings or get_settings()
    _validate_smtp_settings(cfg)
    msg = build_email_message(
        recipient=recipient,
        subject=subject,
        html_content=html_content,
        text_content=text_content,
        settings=cfg,
    )

    use_tls, start_tls = _resolve_tls_flags(cfg)
    username, password = _normalize_smtp_credentials(cfg)

    send_kwargs: dict = {
        "hostname": cfg.SMTP_HOST.strip(),
        "port": cfg.SMTP_PORT,
        "use_tls": use_tls,
        "start_tls": start_tls,
        "timeout": cfg.SMTP_TIMEOUT_SECONDS,
    }
    if username and password:
        send_kwargs["username"] = username
        send_kwargs["password"] = password

    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            errors, response_msg = await aiosmtplib.send(msg, **send_kwargs)
            if errors:
                raise EmailDeliveryError(f"SMTP rejected recipient {msg['To']}: {errors}")

            logger.info("Email sent to %s via %s:%s (%s)", msg["To"], cfg.SMTP_HOST, cfg.SMTP_PORT, response_msg)
            return True
        except aiosmtplib.SMTPAuthenticationError as exc:
            logger.error("SMTP authentication failed when sending to %s (code=%s)", msg["To"], exc.code)
            raise EmailDeliveryError(
                "Gmail SMTP authentication failed. Use your Gmail address and a valid 16-character Google App Password."
            ) from exc
        except aiosmtplib.SMTPRecipientsRefused as exc:
            logger.error("Recipient refused for %s: %s", msg["To"], exc.recipients)
            raise EmailDeliveryError(f"Recipient address refused by SMTP server: {msg['To']}") from exc
        except aiosmtplib.SMTPServerDisconnected as exc:
            last_exc = exc
            logger.warning(
                "Transient SMTP disconnect for %s (attempt %s/2): %s",
                msg["To"],
                attempt + 1,
                exc,
            )
            if attempt == 0:
                await asyncio.sleep(0.5)
                continue
        except (aiosmtplib.SMTPException, OSError, TimeoutError) as exc:
            logger.error("SMTP delivery error for %s via %s:%s: %s", msg["To"], cfg.SMTP_HOST, cfg.SMTP_PORT, exc)
            raise EmailDeliveryError(f"SMTP error sending to {msg['To']}: {exc}") from exc

    raise EmailDeliveryError(f"SMTP error sending to {msg['To']}: {last_exc}") from last_exc


async def send_bulk_emails(
    recipients: Iterable[str],
    subject: str,
    html_content: str,
    text_content: str | None = None,
    *,
    settings: Settings | None = None,
) -> list[BulkEmailResult]:
    """Send individual emails to multiple recipients without exposing addresses to one another."""
    cfg = settings or get_settings()
    results: list[BulkEmailResult] = []
    seen: set[str] = set()

    for raw_recipient in recipients:
        candidate = (raw_recipient or "").strip()
        if candidate.lower() in seen:
            continue
        if candidate:
            seen.add(candidate.lower())

        try:
            await send_email(
                recipient=candidate,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                settings=cfg,
            )
            results.append(BulkEmailResult(recipient=candidate, success=True, detail="Delivered to SMTP server."))
        except Exception as exc:
            results.append(BulkEmailResult(recipient=candidate, success=False, detail=str(exc)))

    return results
