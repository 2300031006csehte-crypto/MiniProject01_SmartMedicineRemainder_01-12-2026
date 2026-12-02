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
