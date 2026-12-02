"""Tests for serverless cron endpoint, Vercel entrypoint, and Transaction Pooler DB config."""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy.pool import NullPool

from app.config import Settings
from app.database import build_engine
from app.services.notification_service import process_reminder_cycle


def test_cron_endpoint_requires_configured_secret_and_valid_bearer_token(client: TestClient):
    # 503 when CRON_SECRET is not configured
    with patch("app.routes.cron.get_settings", return_value=Settings(CRON_SECRET="")):
        res_unconf = client.post("/api/cron/process-reminders")
    assert res_unconf.status_code == 503

    # 401 when missing or wrong Bearer token
    with patch("app.routes.cron.get_settings", return_value=Settings(CRON_SECRET="secret-cron-token-123")):
        res_missing = client.post("/api/cron/process-reminders")
        res_wrong = client.post(
            "/api/cron/process-reminders",
            headers={"Authorization": "Bearer wrong-token"},
        )
    assert res_missing.status_code == 401
    assert res_wrong.status_code == 401

    # 200 when valid Bearer token is provided (POST and GET)
    mock_cycle = MagicMock(
        return_value={
            "generated_reminders": 1,
            "due_notifications": 0,
            "missed_marked": 0,
            "caregiver_alerts": 0,
        }
    )
    with (
        patch("app.routes.cron.get_settings", return_value=Settings(CRON_SECRET="secret-cron-token-123")),
        patch("app.routes.cron.process_reminder_cycle", mock_cycle),
    ):
        res_post = client.post(
            "/api/cron/process-reminders",
            headers={"Authorization": "Bearer secret-cron-token-123"},
        )
        res_get = client.get(
            "/api/cron/process-reminders",
            headers={"Authorization": "Bearer secret-cron-token-123"},
        )

    assert res_post.status_code == 200
    assert res_post.json()["status"] == "ok"
    assert res_post.json()["stats"]["generated_reminders"] == 1
    assert res_get.status_code == 200
    assert mock_cycle.call_count == 2


def test_postgres_advisory_lock_skips_overlapping_cron_run():
    mock_db = MagicMock()
    mock_db.bind.dialect.name = "postgresql"
    mock_db.execute.return_value.scalar.return_value = False

    stats = process_reminder_cycle(mock_db)
    assert stats["skipped_due_to_lock"] == 1
    assert stats["due_notifications"] == 0
    assert stats["missed_marked"] == 0


def test_transaction_pooler_engine_uses_nullpool():
    eng = build_engine(
        "postgresql+psycopg://postgres.ref:pw@aws-0-ap-southeast-2.pooler.supabase.com:6543/postgres?sslmode=require"
    )
    assert isinstance(eng.pool, NullPool)
    eng.dispose()


def test_vercel_api_entrypoint_exports_app():
    from api.index import app as vercel_app
    from app.main import app as main_app

    assert vercel_app is main_app


def test_process_reminder_cycle_keeps_single_transaction_with_advisory_lock(db_session):
    from datetime import date
    from app.models.medicine import Medicine
    from app.models.patient import Patient
    from app.models.prescription import Prescription
    from app.models.user import Profile
    import uuid

    uid = uuid.uuid4()
    prof = Profile(id=uid, full_name="Lock Test", email="locktest@example.com", role="patient", timezone="UTC")
    db_session.add(prof)
    db_session.flush()
    patient = Patient(profile_id=uid)
    db_session.add(patient)
    db_session.flush()
    med = Medicine(patient_id=patient.id, name="Aspirin", type="tablet", instructions="Morning")
    db_session.add(med)
    db_session.flush()
    rx = Prescription(
        patient_id=patient.id,
        medicine_id=med.id,
        dosage="81 mg",
        frequency="Daily",
        schedule_type="daily",
        scheduled_times=["08:00"],
        days_of_week=[],
        start_date=date.today(),
        status="active",
    )
    db_session.add(rx)
    db_session.commit()

    commit_calls = 0
    orig_commit = db_session.commit

    def counting_commit():
        nonlocal commit_calls
        commit_calls += 1
        return orig_commit()

    with patch.object(db_session, "commit", side_effect=counting_commit):
        stats = process_reminder_cycle(db_session)

    assert stats["generated_reminders"] >= 1
    assert commit_calls == 1
