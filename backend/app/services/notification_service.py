"""Notification management and background reminder processing logic."""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.models.caregiver import Caregiver, CaregiverPatient
from app.models.medication_log import MedicationLog
from app.models.notification import Notification
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.models.reminder import Reminder
from app.models.user import Profile
from app.services.reminder_service import generate_reminders_for_all_active
from app.utils.email import send_email_notification
from app.utils.timezone import ensure_utc, utc_to_local_str


def create_notification_idempotent(
    db: Session,
    *,
    recipient: Profile,
    reminder_id: uuid.UUID | None,
    title: str,
    message: str,
    notification_type: str,
    idempotency_key: str | None = None,
    send_email: bool = False,
) -> Notification | None:
    if idempotency_key:
        existing = (
            db.query(Notification)
            .filter(Notification.idempotency_key == idempotency_key)
            .first()
        )
        if existing is not None:
            return None

    delivery_status = "sent"
    if send_email and recipient.email:
        ok, _ = send_email_notification(recipient.email, title, message)
        delivery_status = "sent" if ok else "pending"

    notif = Notification(
        recipient_id=recipient.id,
        reminder_id=reminder_id,
        title=title,
        message=message,
        notification_type=notification_type,
        delivery_status=delivery_status,
        idempotency_key=idempotency_key,
    )
    db.add(notif)
    db.flush()
    return notif


def list_notifications(
    db: Session,
    recipient_id: uuid.UUID,
    unread_only: bool = False,
    limit: int = 50,
) -> list[Notification]:
    query = db.query(Notification).filter(Notification.recipient_id == recipient_id)
    if unread_only:
        query = query.filter(Notification.read_at.is_(None))
    return query.order_by(Notification.created_at.desc()).limit(limit).all()


def mark_notification_read(
    db: Session,
    notification_id: uuid.UUID,
    recipient_id: uuid.UUID,
) -> Notification:
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.recipient_id == recipient_id)
        .first()
    )
    if notif is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    if notif.read_at is None:
        notif.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notif)
    return notif


def create_test_notification(
    db: Session,
    recipient: Profile,
    title: str,
    message: str,
    send_email: bool = False,
) -> Notification:
    notif = create_notification_idempotent(
        db,
        recipient=recipient,
        reminder_id=None,
        title=title,
        message=message,
        notification_type="system",
        idempotency_key=None,
        send_email=send_email,
    )
    db.commit()
    assert notif is not None
    db.refresh(notif)
    return notif


def process_reminder_cycle(db: Session, now_utc: datetime | None = None) -> dict[str, int]:
    """Run one idempotent reminder scheduling & notification processing pass.

    1. Acquire a PostgreSQL transaction advisory lock (when running on Postgres)
       so overlapping cron calls never double-process reminders.
    2. Generate upcoming reminders for active prescriptions.
    3. Send due notifications for pending reminders reaching their scheduled/snoozed time.
    4. Mark overdue pending reminders as missed after grace period and alert caregivers.
    """
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        acquired = db.execute(text("SELECT pg_try_advisory_xact_lock(74920183)")).scalar()
        if not acquired:
            return {
                "generated_reminders": 0,
                "due_notifications": 0,
                "missed_marked": 0,
                "caregiver_alerts": 0,
                "skipped_due_to_lock": 1,
            }

    settings = get_settings()
    now = ensure_utc(now_utc or datetime.now(timezone.utc))
    grace_delta = timedelta(minutes=settings.REMINDER_GRACE_MINUTES)
    due_horizon = now + timedelta(minutes=2)

    generated_count = generate_reminders_for_all_active(db, commit=False)

    pending_reminders = (
        db.query(Reminder)
        .options(
            joinedload(Reminder.prescription)
            .joinedload(Prescription.medicine),
            joinedload(Reminder.prescription)
            .joinedload(Prescription.patient)
            .joinedload(Patient.profile),
        )
        .filter(Reminder.status == "pending")
        .all()
    )

    due_notified = 0
    missed_marked = 0
    caregiver_alerts = 0

    for rem in pending_reminders:
        rx = rem.prescription
        if not rx or not rx.patient or not rx.patient.profile:
            continue

        patient = rx.patient
        patient_profile = patient.profile
        med_name = rx.medicine.name if rx.medicine else "your medicine"
        effective_time = ensure_utc(rem.snoozed_until or rem.scheduled_at)

        # Check overdue -> missed
        if now >= effective_time + grace_delta:
            rem.status = "missed"
            rem.missed_notified_at = now

            db.add(
                MedicationLog(
                    reminder_id=rem.id,
                    patient_id=patient.id,
                    action="missed",
                    action_time=now,
                    notes=f"Automatically marked missed after {settings.REMINDER_GRACE_MINUTES}-minute grace period.",
                )
            )

            local_time_label = utc_to_local_str(rem.scheduled_at, patient_profile.timezone)
            patient_notif = create_notification_idempotent(
                db,
                recipient=patient_profile,
                reminder_id=rem.id,
                title=f"Missed dose: {med_name}",
                message=(
                    f"Your {med_name} ({rx.dosage}) scheduled for {local_time_label} was marked as missed. "
                    "Please check your schedule or mark it if you already took it."
                ),
                notification_type="missed",
                idempotency_key=f"missed:{rem.id}:{patient_profile.id}",
                send_email=True,
            )
            if patient_notif is not None:
                missed_marked += 1

            # Alert all accepted caregivers
            accepted_links = (
                db.query(CaregiverPatient)
                .options(joinedload(CaregiverPatient.caregiver).joinedload(Caregiver.profile))
                .filter(
                    CaregiverPatient.patient_id == patient.id,
                    CaregiverPatient.status == "accepted",
                )
                .all()
            )
            for link in accepted_links:
                cg_profile = link.caregiver.profile if link.caregiver else None
                if cg_profile is None:
                    continue
                cg_time_label = utc_to_local_str(rem.scheduled_at, cg_profile.timezone)
                cg_notif = create_notification_idempotent(
                    db,
                    recipient=cg_profile,
                    reminder_id=rem.id,
                    title=f"Missed dose alert for {patient_profile.full_name}",
                    message=(
                        f"{patient_profile.full_name} missed {med_name} ({rx.dosage}) "
                        f"scheduled for {cg_time_label}."
                    ),
                    notification_type="caregiver_alert",
                    idempotency_key=f"caregiver_missed:{rem.id}:{cg_profile.id}",
                    send_email=True,
                )
                if cg_notif is not None:
                    caregiver_alerts += 1
            continue

        # Check due notification
        if effective_time <= due_horizon and rem.reminder_notified_at is None:
            local_time_label = utc_to_local_str(effective_time, patient_profile.timezone)
            epoch_key = int(effective_time.timestamp())
            notif = create_notification_idempotent(
                db,
                recipient=patient_profile,
                reminder_id=rem.id,
                title=f"Time for {med_name}",
                message=f"Your medicine {med_name} ({rx.dosage}) is due at {local_time_label}.",
                notification_type="due",
                idempotency_key=f"due:{rem.id}:{epoch_key}:{patient_profile.id}",
                send_email=True,
            )
            rem.reminder_notified_at = now
            if notif is not None:
                due_notified += 1

    db.commit()
    return {
        "generated_reminders": generated_count,
        "due_notifications": due_notified,
        "missed_marked": missed_marked,
        "caregiver_alerts": caregiver_alerts,
    }
