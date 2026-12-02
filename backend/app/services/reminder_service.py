"""Reminder generation, scheduling, and medication intake action services."""

import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.models.medication_log import MedicationLog
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.models.reminder import Reminder
from app.schemas.reminder import (
    MedicationLogResponse,
    ReminderCreate,
    ReminderResponse,
    ReminderUpdate,
)
from app.utils.timezone import ensure_utc, local_date_time_to_utc, safe_zoneinfo


def _reminder_to_response(rem: Reminder) -> ReminderResponse:
    rx = rem.prescription
    med = rx.medicine if rx else None
    effective = ensure_utc(rem.snoozed_until or rem.scheduled_at)
    return ReminderResponse(
        id=rem.id,
        prescription_id=rem.prescription_id,
        patient_id=rx.patient_id if rx else uuid.UUID(int=0),
        medicine_id=rx.medicine_id if rx else uuid.UUID(int=0),
        medicine_name=med.name if med else "",
        medicine_type=med.type if med else "tablet",
        dosage=rx.dosage if rx else "",
        instructions=med.instructions if med else "",
        scheduled_at=ensure_utc(rem.scheduled_at),
        effective_at=effective,
        status=rem.status,
        snoozed_until=ensure_utc(rem.snoozed_until) if rem.snoozed_until else None,
        created_at=ensure_utc(rem.created_at),
        updated_at=ensure_utc(rem.updated_at),
    )


def generate_reminders_for_prescription(
    db: Session,
    rx: Prescription,
    tz_name: str = "UTC",
    lookahead_days: int | None = None,
) -> int:
    """Idempotently generate upcoming reminders for an active prescription."""
    if rx.status != "active" or not rx.scheduled_times:
        return 0

    days_ahead = lookahead_days if lookahead_days is not None else get_settings().REMINDER_LOOKAHEAD_DAYS
    local_today = datetime.now(safe_zoneinfo(tz_name)).date()
    window_start = max(rx.start_date, local_today)
    window_end = local_today + timedelta(days=days_ahead)
    if rx.end_date is not None:
        window_end = min(window_end, rx.end_date)

    if window_end < window_start:
        return 0

    existing_timestamps = {
        ensure_utc(row[0])
        for row in db.query(Reminder.scheduled_at)
        .filter(Reminder.prescription_id == rx.id)
        .all()
    }

    created_count = 0
    cursor = window_start
    while cursor <= window_end:
        if rx.schedule_type in ("weekly", "custom") and rx.days_of_week:
            if cursor.weekday() not in rx.days_of_week:
                cursor += timedelta(days=1)
                continue

        for hhmm in rx.scheduled_times:
            scheduled_utc = local_date_time_to_utc(cursor, hhmm, tz_name=tz_name)
            if scheduled_utc not in existing_timestamps:
                db.add(
                    Reminder(
                        prescription_id=rx.id,
                        scheduled_at=scheduled_utc,
                        status="pending",
                    )
                )
                existing_timestamps.add(scheduled_utc)
                created_count += 1
        cursor += timedelta(days=1)

    return created_count


def generate_reminders_for_all_active(db: Session, commit: bool = True) -> int:
    """Generate upcoming reminders for every active prescription in the database."""
    active_prescriptions = (
        db.query(Prescription)
        .options(joinedload(Prescription.patient).joinedload(Patient.profile))
        .filter(Prescription.status == "active")
        .all()
    )
    total_created = 0
    for rx in active_prescriptions:
        tz_name = rx.patient.profile.timezone if rx.patient and rx.patient.profile else "UTC"
        total_created += generate_reminders_for_prescription(db, rx, tz_name=tz_name)
    if total_created:
        if commit:
            db.commit()
        else:
            db.flush()
    return total_created


def list_reminders(
    db: Session,
    patient_id: uuid.UUID,
    status_filter: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[ReminderResponse]:
    query = (
        db.query(Reminder)
        .join(Prescription, Reminder.prescription_id == Prescription.id)
        .options(joinedload(Reminder.prescription).joinedload(Prescription.medicine))
        .filter(Prescription.patient_id == patient_id)
    )
    if status_filter in ("pending", "taken", "missed", "skipped"):
        query = query.filter(Reminder.status == status_filter)
    if start_date is not None:
        start_dt = datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)
        query = query.filter(Reminder.scheduled_at >= start_dt)
    if end_date is not None:
        end_dt = datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc)
        query = query.filter(Reminder.scheduled_at <= end_dt)

    rows = query.order_by(Reminder.scheduled_at.asc()).all()
    return [_reminder_to_response(r) for r in rows]


def list_today_reminders(
    db: Session,
    patient: Patient,
) -> list[ReminderResponse]:
    tz_name = patient.profile.timezone if patient.profile else "UTC"
    local_tz = safe_zoneinfo(tz_name)
    today_local = datetime.now(local_tz).date()
    start_utc = datetime.combine(today_local, datetime.min.time(), tzinfo=local_tz).astimezone(timezone.utc)
    end_utc = datetime.combine(today_local, datetime.max.time(), tzinfo=local_tz).astimezone(timezone.utc)

    rows = (
        db.query(Reminder)
        .join(Prescription, Reminder.prescription_id == Prescription.id)
        .options(joinedload(Reminder.prescription).joinedload(Prescription.medicine))
        .filter(
            Prescription.patient_id == patient.id,
            Reminder.scheduled_at >= start_utc,
            Reminder.scheduled_at <= end_utc,
        )
        .order_by(Reminder.scheduled_at.asc())
        .all()
    )
    return [_reminder_to_response(r) for r in rows]


def list_upcoming_reminders(
    db: Session,
    patient_id: uuid.UUID,
    limit: int = 20,
) -> list[ReminderResponse]:
    now_utc = datetime.now(timezone.utc)
    rows = (
        db.query(Reminder)
        .join(Prescription, Reminder.prescription_id == Prescription.id)
        .options(joinedload(Reminder.prescription).joinedload(Prescription.medicine))
        .filter(
            Prescription.patient_id == patient_id,
            Reminder.status == "pending",
            Reminder.scheduled_at >= now_utc - timedelta(hours=2),
        )
        .order_by(Reminder.scheduled_at.asc())
        .limit(limit)
        .all()
    )
    return [_reminder_to_response(r) for r in rows]


def create_manual_reminder(
    db: Session,
    patient_id: uuid.UUID,
    payload: ReminderCreate,
) -> ReminderResponse:
    rx = (
        db.query(Prescription)
        .options(joinedload(Prescription.medicine))
        .filter(Prescription.id == payload.prescription_id, Prescription.patient_id == patient_id)
        .first()
    )
    if rx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found.")

    scheduled_utc = ensure_utc(payload.scheduled_at)
    existing = (
        db.query(Reminder)
        .filter(Reminder.prescription_id == rx.id, Reminder.scheduled_at == scheduled_utc)
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A reminder for this prescription already exists at the specified time.",
        )

    rem = Reminder(prescription_id=rx.id, scheduled_at=scheduled_utc, status="pending")
    db.add(rem)
    db.commit()
    db.refresh(rem)
    rem = _get_patient_reminder_or_404(db, rem.id, patient_id)
    return _reminder_to_response(rem)


def _get_patient_reminder_or_404(
    db: Session,
    reminder_id: uuid.UUID,
    patient_id: uuid.UUID,
) -> Reminder:
    rem = (
        db.query(Reminder)
        .join(Prescription, Reminder.prescription_id == Prescription.id)
        .options(joinedload(Reminder.prescription).joinedload(Prescription.medicine))
        .filter(Reminder.id == reminder_id, Prescription.patient_id == patient_id)
        .first()
    )
    if rem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.")
    return rem


def update_reminder(
    db: Session,
    reminder_id: uuid.UUID,
    patient_id: uuid.UUID,
    payload: ReminderUpdate,
) -> ReminderResponse:
    rem = _get_patient_reminder_or_404(db, reminder_id, patient_id)
    if payload.scheduled_at is not None:
        rem.scheduled_at = ensure_utc(payload.scheduled_at)
    if payload.status is not None:
        rem.status = payload.status
    db.commit()
    rem = _get_patient_reminder_or_404(db, rem.id, patient_id)
    return _reminder_to_response(rem)


def record_reminder_action(
    db: Session,
    reminder_id: uuid.UUID,
    patient_id: uuid.UUID,
    action: str,
    notes: str | None = "",
    snooze_minutes: int = 15,
) -> ReminderResponse:
    rem = _get_patient_reminder_or_404(db, reminder_id, patient_id)
    now_utc = datetime.now(timezone.utc)

    if action == "taken":
        rem.status = "taken"
        rem.snoozed_until = None
    elif action == "skipped":
        rem.status = "skipped"
        rem.snoozed_until = None
    elif action == "snoozed":
        rem.status = "pending"
        rem.snoozed_until = now_utc + timedelta(minutes=snooze_minutes)
        rem.reminder_notified_at = None
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported reminder action.")

    log = MedicationLog(
        reminder_id=rem.id,
        patient_id=patient_id,
        action=action,
        action_time=now_utc,
        notes=(notes or "").strip(),
    )
    db.add(log)
    db.commit()
    rem = _get_patient_reminder_or_404(db, rem.id, patient_id)
    return _reminder_to_response(rem)


def list_medication_history(
    db: Session,
    patient_id: uuid.UUID,
    action_filter: str | None = None,
    search: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[MedicationLogResponse]:
    query = (
        db.query(MedicationLog)
        .join(Reminder, MedicationLog.reminder_id == Reminder.id)
        .join(Prescription, Reminder.prescription_id == Prescription.id)
        .options(
            joinedload(MedicationLog.reminder)
            .joinedload(Reminder.prescription)
            .joinedload(Prescription.medicine)
        )
        .filter(MedicationLog.patient_id == patient_id)
    )
    if action_filter in ("taken", "missed", "skipped", "snoozed"):
        query = query.filter(MedicationLog.action == action_filter)
    if start_date is not None:
        query = query.filter(
            MedicationLog.action_time >= datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)
        )
    if end_date is not None:
        query = query.filter(
            MedicationLog.action_time <= datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc)
        )

    rows = query.order_by(MedicationLog.action_time.desc()).offset(offset).limit(limit).all()

    results: list[MedicationLogResponse] = []
    search_lower = search.strip().lower() if search else None
    for row in rows:
        rx = row.reminder.prescription if row.reminder else None
        med = rx.medicine if rx else None
        med_name = med.name if med else ""
        if search_lower and search_lower not in med_name.lower():
            continue
        results.append(
            MedicationLogResponse(
                id=row.id,
                reminder_id=row.reminder_id,
                patient_id=row.patient_id,
                medicine_name=med_name,
                dosage=rx.dosage if rx else "",
                action=row.action,
                action_time=ensure_utc(row.action_time),
                scheduled_at=ensure_utc(row.reminder.scheduled_at) if row.reminder else ensure_utc(row.action_time),
                notes=row.notes,
            )
        )
    return results
