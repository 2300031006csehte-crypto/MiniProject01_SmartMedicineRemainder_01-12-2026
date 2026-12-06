"""MediPal AI Adherence Assistant routes."""

import asyncio
import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
    resolve_authorized_patient,
)
from app.core.rate_limit import client_ip, rate_limiter
from app.database import get_db
from app.schemas.ai import (
    AIAnalyzeRequest,
    AIChatRequest,
    AIChatResponse,
    AIInsightResponse,
)
from app.services import ai_service

router = APIRouter(prefix="/api/ai", tags=["AI Assistant"])


@router.post("/chat", response_model=AIChatResponse)
async def ai_chat(
    payload: AIChatRequest,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rate_limiter.check(
        f"ai:chat:{current_user.id}:{client_ip(request)}",
        limit=get_settings().RATE_LIMIT_AI_PER_MINUTE,
    )
    patient = await asyncio.to_thread(
        resolve_authorized_patient,
        db,
        current_user,
        patient_id=payload.patient_id,
        require_write=False,
    )
    return await ai_service.chat_with_assistant(
        db,
        patient,
        user_message=payload.message,
        previous_interaction_id=payload.previous_interaction_id,
        days=payload.days,
    )


@router.get("/insights", response_model=list[AIInsightResponse])
def get_insights(
    patient_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = resolve_authorized_patient(db, current_user, patient_id=patient_id, require_write=False)
    return ai_service.list_insights(db, patient.id, limit=limit)


@router.post("/analyze-adherence", response_model=AIInsightResponse)
def analyze_adherence(
    payload: AIAnalyzeRequest | None = None,
    request: Request = None,  # type: ignore[assignment]
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if request is not None:
        rate_limiter.check(
            f"ai:analyze:{current_user.id}:{client_ip(request)}",
            limit=get_settings().RATE_LIMIT_AI_PER_MINUTE,
        )
    req = payload or AIAnalyzeRequest()
    patient = resolve_authorized_patient(db, current_user, patient_id=req.patient_id, require_write=False)
    return ai_service.generate_and_save_insights(db, patient, days=req.days)
