"""Notification and email delivery routes."""

import html
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import AuthenticatedUser, get_current_user
from app.core.rate_limit import client_ip, rate_limiter
from app.database import get_db
from app.schemas.notification import (
    NotificationResponse,
    SendEmailRequest,
    SendEmailResponse,
    TestNotificationRequest,
)
from app.services import notification_service
from app.services.email_service import (
    EmailConfigurationError,
    EmailDeliveryError,
    send_email,
)

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationResponse])
def get_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return notification_service.list_notifications(
        db,
        current_user.id,
        unread_only=unread_only,
        limit=limit,
    )


@router.put("/{notification_id}/read", response_model=NotificationResponse)
def mark_as_read(
    notification_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return notification_service.mark_notification_read(db, notification_id, current_user.id)


@router.post("/test", response_model=NotificationResponse)
def send_test_notification(
    payload: TestNotificationRequest | None = None,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = payload or TestNotificationRequest()
    return notification_service.create_test_notification(
        db,
        current_user.profile,
        title=req.title,
        message=req.message,
        send_email=req.send_email,
    )


@router.post("/send-email", response_model=SendEmailResponse)
async def send_custom_email(
    payload: SendEmailRequest,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
):
    """Send an email dynamically to any valid recipient via the configured SMTP service."""
    rate_limiter.check(
        f"email:send:{current_user.id}:{client_ip(request)}",
        limit=20,
    )

    escaped_body = html.escape(payload.message).replace("\n", "<br>")
    escaped_subject = html.escape(payload.subject)
    html_content = (
        "<html><body style='font-family: Arial, sans-serif; color: #26344A; background: #F8F7FF; padding: 24px;'>"
        "<div style='max-width: 560px; margin: auto; background: #FFFFFF; border-radius: 16px; padding: 24px; border: 1px solid #E5E1F8;'>"
        f"<h2 style='margin-top: 0; color: #26344A;'>{escaped_subject}</h2>"
        f"<p style='line-height: 1.6;'>{escaped_body}</p>"
        "<hr style='border: none; border-top: 1px solid #E5E1F8; margin: 20px 0;' />"
        "<p style='font-size: 13px; color: #50607A;'>Sent by MediPal – Smart Medicine Reminder</p>"
        "</div></body></html>"
    )

    try:
        await send_email(
            recipient=str(payload.recipient),
            subject=payload.subject,
            html_content=html_content,
            text_content=payload.message,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except EmailConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except EmailDeliveryError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return SendEmailResponse(
        success=True,
        recipient=str(payload.recipient),
        subject=payload.subject,
        detail="Email sent successfully.",
    )
