"""MediPal AI Medication Adherence Assistant powered by Google Gemini API."""

import asyncio
import json
import logging
import time
import uuid
from datetime import date, datetime, timedelta, timezone

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.models.ai_insight import AIInsight
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.schemas.ai import AIChatResponse
from app.services.adherence_service import get_adherence_summary
from app.services.reminder_service import list_medication_history

logger = logging.getLogger(__name__)

GEMINI_TIMEOUT_SECONDS = 25.0
GEMINI_TIMEOUT_MS = int(GEMINI_TIMEOUT_SECONDS * 1000)


class GeminiConfigurationError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or still a placeholder."""

SAFETY_NOTICE = (
    "MediPal AI provides general adherence support based on your recorded schedule. "
    "It does not diagnose conditions, prescribe medicines, or replace your doctor or pharmacist."
)

SYSTEM_INSTRUCTION = """You are MediPal AI Assistant, a warm, empathetic, clear medication adherence companion designed especially for senior citizens and caregivers.

STRICT SAFETY RULES (NEVER VIOLATE):
1. NEVER diagnose any medical condition.
2. NEVER prescribe medicines or recommend starting/stopping any medicine.
3. NEVER suggest changing a medicine's dosage, strength, or prescribed frequency.
4. NEVER invent or fabricate medication records, dates, or adherence numbers. Base every number and medicine reference strictly on the JSON adherence context provided.
5. If the user asks a clinical or medical question (e.g., side effects, drug interactions, symptoms, changing doses), politely advise them to consult their doctor, pharmacist, or qualified healthcare professional.
6. Clearly distinguish practical routine-building suggestions (such as pairing with meals, setting an extra reminder, or involving a caregiver) from medical advice.
7. Keep sentences simple, reassuring, respectful, and easy to read for older adults."""


def build_adherence_context(db: Session, patient: Patient, days: int = 30) -> dict:
    end_d = datetime.now(timezone.utc).date()
    start_d = end_d - timedelta(days=max(days - 1, 0))
    summary = get_adherence_summary(db, patient, start_date=start_d, end_date=end_d)

    active_prescriptions = (
        db.query(Prescription)
        .options(joinedload(Prescription.medicine))
        .filter(Prescription.patient_id == patient.id, Prescription.status == "active")
        .all()
    )
    recent_history = list_medication_history(db, patient.id, limit=25)

    return {
        "patient_name": patient.profile.full_name if patient.profile else "Patient",
        "date_range": {"start": str(summary.date_range_start), "end": str(summary.date_range_end)},
        "summary": {
            "total_scheduled": summary.total_scheduled,
            "taken_count": summary.taken_count,
            "missed_count": summary.missed_count,
            "skipped_count": summary.skipped_count,
            "pending_count": summary.pending_count,
            "overall_adherence_percentage": summary.adherence_percentage,
            "weekly_adherence_percentage": summary.weekly_adherence_percentage,
            "taken_today": summary.taken_today,
            "missed_today": summary.missed_today,
            "pending_today": summary.pending_today,
            "missed_by_time_of_day": summary.missed_by_time_of_day,
        },
        "medicine_breakdown": [m.model_dump() for m in summary.medicine_breakdown],
        "active_prescriptions": [
            {
                "medicine": rx.medicine.name if rx.medicine else "",
                "type": rx.medicine.type if rx.medicine else "tablet",
                "dosage": rx.dosage,
                "frequency": rx.frequency,
                "scheduled_times": rx.scheduled_times,
            }
            for rx in active_prescriptions
        ],
        "recent_logs": [
            {
                "medicine": h.medicine_name,
                "action": h.action,
                "scheduled_at": h.scheduled_at.isoformat(),
                "action_time": h.action_time.isoformat(),
            }
            for h in recent_history[:12]
        ],
    }


def _deterministic_adherence_summary(context: dict, user_question: str | None = None) -> str:
    """Data-grounded fallback response when GEMINI_API_KEY is not configured or unreachable."""
    s = context["summary"]
    total_decided = s["taken_count"] + s["missed_count"] + s["skipped_count"]
    if total_decided == 0 and not context["active_prescriptions"]:
        return (
            "You do not have any recorded medicine doses or active prescriptions yet. "
            "Once you add a medicine and log your doses, I can analyze your routine and share helpful insights."
        )

    tod = s["missed_by_time_of_day"]
    top_missed_tod = max(tod.items(), key=lambda item: item[1])
    worst_med = None
    if context["medicine_breakdown"]:
        worst_med = max(context["medicine_breakdown"], key=lambda m: m["missed"])

    parts = [
        f"In the period {context['date_range']['start']} to {context['date_range']['end']}, "
        f"your overall medication adherence is {s['overall_adherence_percentage']}% "
        f"(7-day adherence: {s['weekly_adherence_percentage']}%), with {s['taken_count']} taken, "
        f"{s['missed_count']} missed, and {s['skipped_count']} skipped doses."
    ]

    if top_missed_tod[1] > 0:
        parts.append(
            f"Most missed doses occurred in the {top_missed_tod[0]} ({top_missed_tod[1]} missed). "
            f"You could try pairing your {top_missed_tod[0]} dose with a daily habit like a meal or tea, "
            "or asking a caregiver to send a friendly check-in."
        )

    if worst_med and worst_med["missed"] > 0:
        parts.append(
            f"The medicine missed most often is {worst_med['medicine_name']} ({worst_med['missed']} missed doses)."
        )

    if user_question and any(k in user_question.lower() for k in ("stop", "change", "dosage", "side effect", "pain", "diagnos")):
        parts.append(
            "For any questions about changing your dose, stopping a medicine, or health symptoms, "
            "please speak directly with your doctor or pharmacist."
        )

    return " ".join(parts)


def _is_timeout_error(exc: BaseException) -> bool:
    """Return True if an exception represents an upstream or async timeout."""
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, httpx.TimeoutException)):
        return True
    cause = getattr(exc, "__cause__", None)
    if cause is not None and isinstance(cause, (TimeoutError, asyncio.TimeoutError, httpx.TimeoutException)):
        return True
    return getattr(exc, "code", None) in (408, 504)


def _safe_error_message(exc: BaseException, secret: str) -> str:
    """Format an upstream exception message without leaking configured secrets."""
    msg = f"{type(exc).__name__}: {exc}".strip()
    if secret and len(secret) > 4:
        msg = msg.replace(secret, "[REDACTED]")
    return msg[:300]


def _call_gemini(prompt: str, previous_interaction_id: str | None = None) -> tuple[str, str | None]:
    del previous_interaction_id
    settings = get_settings()
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY.startswith("your-"):
        raise GeminiConfigurationError("GEMINI_API_KEY is not configured.")

    from google import genai
    from google.genai import types

    model = (settings.GEMINI_MODEL or "").strip() or "gemini-2.5-flash"
    http_options = types.HttpOptions(
        timeout=GEMINI_TIMEOUT_MS,
        retry_options=types.HttpRetryOptions(attempts=1),
    )
    thinking_config = (
        types.ThinkingConfig(thinking_budget=0)
        if "2.5" in model
        else None
    )
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        thinking_config=thinking_config,
    )

    with genai.Client(api_key=settings.GEMINI_API_KEY, http_options=http_options) as client:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )

    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise RuntimeError("Empty response received from Gemini.")
    return text, None


async def chat_with_assistant(
    db: Session,
    patient: Patient,
    user_message: str,
    previous_interaction_id: str | None = None,
    days: int = 30,
) -> AIChatResponse:
    settings = get_settings()
    try:
        context = await asyncio.to_thread(build_adherence_context, db, patient, days)
    except Exception as exc:
        logger.exception("Failed to build medication adherence context for patient %s", patient.id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to load medication adherence data for the AI assistant.",
        ) from exc

    prompt = (
        "Here is the patient's actual recorded medication adherence data from MediPal (JSON):\n"
        f"{json.dumps(context, indent=2)}\n\n"
        f"User question: {user_message}\n\n"
        "Answer warmly and concisely using ONLY the facts above and following all safety rules."
    )

    started = time.monotonic()
    try:
        reply, interaction_id = await asyncio.wait_for(
            asyncio.to_thread(_call_gemini, prompt, previous_interaction_id),
            timeout=GEMINI_TIMEOUT_SECONDS,
        )
        elapsed = time.monotonic() - started
        logger.info("Gemini AI chat completed in %.2fs (model=%s)", elapsed, settings.GEMINI_MODEL)
        return AIChatResponse(
            reply=reply,
            interaction_id=interaction_id,
            model_used=settings.GEMINI_MODEL,
            used_fallback=False,
            safety_notice=SAFETY_NOTICE,
            adherence_snapshot=context["summary"],
        )
    except GeminiConfigurationError as exc:
        logger.warning("Gemini API not configured (%s); returning grounded adherence summary.", exc)
        fallback_reply = _deterministic_adherence_summary(context, user_question=user_message)
        return AIChatResponse(
            reply=fallback_reply,
            interaction_id=None,
            model_used="adherence-analyzer-fallback",
            used_fallback=True,
            safety_notice=SAFETY_NOTICE,
            adherence_snapshot=context["summary"],
        )
    except Exception as exc:
        elapsed = time.monotonic() - started
        if _is_timeout_error(exc):
            logger.error(
                "Gemini AI chat timed out after %.2fs (limit=%ss, model=%s): %s",
                elapsed,
                GEMINI_TIMEOUT_SECONDS,
                settings.GEMINI_MODEL,
                exc,
            )
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail=(
                    f"MediPal AI timed out after {int(GEMINI_TIMEOUT_SECONDS)} seconds "
                    "while waiting for the Gemini API. Please try again."
                ),
            ) from exc

        logger.exception(
            "Gemini AI chat failed after %.2fs (model=%s)",
            elapsed,
            settings.GEMINI_MODEL,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"MediPal AI upstream error: {_safe_error_message(exc, settings.GEMINI_API_KEY)}",
        ) from exc


def generate_and_save_insights(db: Session, patient: Patient, days: int = 30) -> AIInsight:
    context = build_adherence_context(db, patient, days=days)
    prompt = (
        "Analyze this patient's medication adherence data and produce 3 short, friendly, actionable "
        "adherence insights (highlighting weekly performance, any recurring missed time-of-day patterns, "
        "and gentle routine tips without giving medical advice):\n"
        f"{json.dumps(context, indent=2)}"
    )

    try:
        insight_text, _ = _call_gemini(prompt)
    except Exception as exc:
        logger.warning("Gemini insight generation fallback (%s)", exc)
        insight_text = _deterministic_adherence_summary(context)

    start_d = date.fromisoformat(context["date_range"]["start"])
    end_d = date.fromisoformat(context["date_range"]["end"])
    insight = AIInsight(
        patient_id=patient.id,
        insight_type="adherence_analysis",
        insight_text=insight_text,
        date_range_start=start_d,
        date_range_end=end_d,
    )
    db.add(insight)
    db.commit()
    db.refresh(insight)
    return insight


def list_insights(db: Session, patient_id: uuid.UUID, limit: int = 10) -> list[AIInsight]:
    return (
        db.query(AIInsight)
        .filter(AIInsight.patient_id == patient_id)
        .order_by(AIInsight.generated_at.desc())
        .limit(limit)
        .all()
    )
