"""Tests for adherence analytics and AI assistant endpoints."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.medicine import Medicine
from app.models.prescription import Prescription
from app.models.reminder import Reminder


def test_analytics_and_ai_endpoints(
    client: TestClient,
    db_session: Session,
    patient_user: dict,
    second_patient_user: dict,
):
    med = Medicine(patient_id=patient_user["patient"].id, name="Vitamin D", type="capsule", instructions="After lunch")
    db_session.add(med)
    db_session.flush()

    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    rx = Prescription(
        patient_id=patient_user["patient"].id,
        medicine_id=med.id,
        dosage="1000 IU",
        frequency="Daily",
        schedule_type="daily",
        scheduled_times=["19:00"],
        days_of_week=[],
        start_date=(now - timedelta(days=5)).date(),
        end_date=now.date(),
        status="active",
    )
    db_session.add(rx)
    db_session.flush()

    # 3 taken, 1 missed (evening)
    for i in range(3):
        db_session.add(
            Reminder(
                prescription_id=rx.id,
                scheduled_at=(now - timedelta(days=i + 1)).replace(hour=19),
                status="taken",
            )
        )
    db_session.add(
        Reminder(
            prescription_id=rx.id,
            scheduled_at=(now - timedelta(days=4)).replace(hour=19),
            status="missed",
        )
    )
    db_session.commit()

    summary = client.get("/api/analytics/adherence", headers=patient_user["headers"]).json()
    assert summary["taken_count"] == 3
    assert summary["missed_count"] == 1
    assert summary["adherence_percentage"] == 75.0
    assert summary["missed_by_time_of_day"]["evening"] == 1

    daily = client.get("/api/analytics/daily", headers=patient_user["headers"]).json()
    assert len(daily) >= 1

    # AI chat fallback when no Gemini key configured
    chat_res = client.post(
        "/api/ai/chat",
        headers=patient_user["headers"],
        json={"message": "How is my adherence this week?"},
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert "75.0%" in chat_data["reply"]
    assert chat_data["safety_notice"]

    # AI chat with mocked Gemini interaction
    with patch("app.services.ai_service._call_gemini") as mock_gemini:
        mock_gemini.return_value = ("Your adherence is 75.0% with one missed evening dose.", "int-123")
        ai_res = client.post(
            "/api/ai/chat",
            headers=patient_user["headers"],
            json={"message": "What patterns do you see?"},
        )
    assert ai_res.status_code == 200
    assert ai_res.json()["interaction_id"] == "int-123"
    assert ai_res.json()["used_fallback"] is False

    # Analyze & persist insight
    insight_res = client.post("/api/ai/analyze-adherence", headers=patient_user["headers"], json={"days": 30})
    assert insight_res.status_code == 200
    insights_list = client.get("/api/ai/insights", headers=patient_user["headers"]).json()
    assert len(insights_list) == 1

    # Unauthorized patient cannot query another patient's AI insights
    unauth = client.post(
        "/api/ai/chat",
        headers=second_patient_user["headers"],
        json={"message": "Show data", "patient_id": str(patient_user["patient"].id)},
    )
    assert unauth.status_code == 403


def test_ai_chat_enforces_timeout_and_upstream_error_responses(
    client: TestClient,
    patient_user: dict,
    monkeypatch,
):
    from types import SimpleNamespace
    import time

    from app.config import get_settings
    from app.services import ai_service

    monkeypatch.setenv("GEMINI_API_KEY", "test-secret-gemini-key-value")
    get_settings.cache_clear()

    try:
        # 1. Timeout enforces HTTP 504 JSON response instead of hanging
        monkeypatch.setattr(ai_service, "GEMINI_TIMEOUT_SECONDS", 0.05)

        def _slow_gemini(_prompt: str, _prev_id: str | None = None):
            time.sleep(0.3)
            return ("too late", None)

        with patch("app.services.ai_service._call_gemini", side_effect=_slow_gemini):
            timeout_res = client.post(
                "/api/ai/chat",
                headers=patient_user["headers"],
                json={"message": "Check timeout"},
            )
        assert timeout_res.status_code == 504
        assert "timed out" in timeout_res.json()["detail"].lower()

        # 2. Upstream error returns HTTP 502 JSON error without leaking API key
        def _failing_gemini(_prompt: str, _prev_id: str | None = None):
            raise RuntimeError("Upstream failed with test-secret-gemini-key-value")

        with patch("app.services.ai_service._call_gemini", side_effect=_failing_gemini):
            err_res = client.post(
                "/api/ai/chat",
                headers=patient_user["headers"],
                json={"message": "Check error"},
            )
        assert err_res.status_code == 502
        detail = err_res.json()["detail"]
        assert "upstream error" in detail.lower()
        assert "test-secret-gemini-key-value" not in detail
        assert "[REDACTED]" in detail

        # 3. _call_gemini passes gemini-3.5-flash-lite, timeout=25000, attempts=1 (without thinking_config)
        captured: dict = {}

        class _FakeClient:
            def __init__(self, **kwargs):
                captured["client_kwargs"] = kwargs
                self.models = SimpleNamespace(generate_content=self._generate_content)

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                captured["closed"] = True

            def _generate_content(self, **kwargs):
                captured["generate_kwargs"] = kwargs
                return SimpleNamespace(text="On track!")

        with patch("google.genai.Client", _FakeClient):
            reply, interaction_id = ai_service._call_gemini("hello", previous_interaction_id="int-1")

        assert reply == "On track!"
        assert interaction_id is None
        assert captured["closed"] is True
        http_opts = captured["client_kwargs"]["http_options"]
        assert http_opts.timeout == ai_service.GEMINI_TIMEOUT_MS
        assert http_opts.retry_options.attempts == 1
        assert captured["generate_kwargs"]["model"] == "gemini-3.5-flash-lite"
        assert captured["generate_kwargs"]["config"].thinking_config is None
    finally:
        monkeypatch.setenv("GEMINI_API_KEY", "")
        get_settings.cache_clear()
