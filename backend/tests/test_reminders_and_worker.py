"""Tests for reminder actions, background worker idempotency, and missed-dose caregiver alerts."""

from datetime import date, datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.caregiver import CaregiverPatient
from app.models.medicine import Medicine
from app.models.notification import Notification
from app.models.prescription import Prescription
from app.models.reminder import Reminder
from app.services.notification_service import process_reminder_cycle


def test_reminder_actions_taken_snooze_skip(client: TestClient, patient_user: dict):
    med = client.post(
        "/api/medicines",
        headers=patient_user["headers"],
        json={"name": "Lisinopril", "type": "tablet", "instructions": "Morning"},
    ).json()

    today = date.today()
    client.post(
        "/api/prescriptions",
        headers=patient_user["headers"],
        json={
            "medicine_id": med["id"],
            "dosage": "10 mg",
            "frequency": "Three times",
            "schedule_type": "daily",
            "scheduled_times": ["08:00", "14:00", "20:00"],
            "days_of_week": [],
            "start_date": str(today),
            "end_date": str(today),
            "status": "active",
        },
    )

    rems = client.get("/api/reminders", headers=patient_user["headers"]).json()
    assert len(rems) == 3

    taken = client.post(f"/api/reminders/{rems[0]['id']}/taken", headers=patient_user["headers"], json={"notes": "Done"})
    assert taken.status_code == 200
    assert taken.json()["status"] == "taken"

    snoozed = client.post(
        f"/api/reminders/{rems[1]['id']}/snooze",
        headers=patient_user["headers"],
        json={"snooze_minutes": 30},
    )
    assert snoozed.status_code == 200
    assert snoozed.json()["status"] == "pending"
    assert snoozed.json()["snoozed_until"] is not None

    skipped = client.post(f"/api/reminders/{rems[2]['id']}/skip", headers=patient_user["headers"], json={"notes": "Fasting"})
    assert skipped.status_code == 200
    assert skipped.json()["status"] == "skipped"

    history = client.get("/api/history", headers=patient_user["headers"]).json()
    assert len(history) == 3
    assert {item["action"] for item in history} == {"taken", "snoozed", "skipped"}


def test_worker_due_and_missed_notifications_are_idempotent(
    db_session: Session,
    patient_user: dict,
    caregiver_user: dict,
):
    # Accept caregiver link
    link = CaregiverPatient(
        caregiver_id=caregiver_user["caregiver"].id,
        patient_id=patient_user["patient"].id,
        relationship_label="Son",
        status="accepted",
    )
    db_session.add(link)

    med = Medicine(patient_id=patient_user["patient"].id, name="Atorvastatin", type="tablet", instructions="Evening")
    db_session.add(med)
    db_session.flush()

    now = datetime.now(timezone.utc)
    rx = Prescription(
        patient_id=patient_user["patient"].id,
        medicine_id=med.id,
        dosage="20 mg",
        frequency="Daily",
        schedule_type="daily",
        scheduled_times=["21:00"],
        days_of_week=[],
        start_date=now.date(),
        end_date=now.date(),
        status="active",
    )
    db_session.add(rx)
    db_session.flush()

    due_rem = Reminder(prescription_id=rx.id, scheduled_at=now, status="pending")
    overdue_rem = Reminder(prescription_id=rx.id, scheduled_at=now - timedelta(hours=2), status="pending")
    db_session.add_all([due_rem, overdue_rem])
    db_session.commit()

    stats_first = process_reminder_cycle(db_session, now_utc=now)
    assert stats_first["due_notifications"] == 1
    assert stats_first["missed_marked"] == 1
    assert stats_first["caregiver_alerts"] == 1

    # Running again immediately must NOT duplicate notifications
    stats_second = process_reminder_cycle(db_session, now_utc=now)
    assert stats_second["due_notifications"] == 0
    assert stats_second["missed_marked"] == 0
    assert stats_second["caregiver_alerts"] == 0

    total_notifs = db_session.query(Notification).count()
    assert total_notifs == 3  # 1 due + 1 missed for patient + 1 caregiver_alert
