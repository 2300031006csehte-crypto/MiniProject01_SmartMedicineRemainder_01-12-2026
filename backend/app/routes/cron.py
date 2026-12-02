"""Scheduled cron endpoint for serverless reminder processing (triggered by Supabase pg_cron + pg_net)."""

import hmac

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.services.notification_service import process_reminder_cycle

router = APIRouter(prefix="/api/cron", tags=["Cron"])
cron_bearer = HTTPBearer(auto_error=False)


def _verify_cron_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(cron_bearer),
) -> None:
    secret = (get_settings().CRON_SECRET or "").strip()
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="CRON_SECRET is not configured on the server.",
        )
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing cron authorization token.",
        )
    if not hmac.compare_digest(credentials.credentials.strip(), secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid cron authorization token.",
        )


@router.post("/process-reminders")
@router.get("/process-reminders")
def run_scheduled_reminders(
    _: None = Depends(_verify_cron_token),
    db: Session = Depends(get_db),
):
    """Run one idempotent reminder scheduling and notification cycle."""
    stats = process_reminder_cycle(db)
    return {"status": "ok", "stats": stats}
