"""Medication adherence analytics and trend calculation service."""

import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session, joinedload

from app.models.patient import Patient
from app.models.prescription import Prescription
from app.models.reminder import Reminder
from app.schemas.analytics import (
    AdherencePeriodPoint,
    AdherenceSummaryResponse,
    MedicineAdherenceStat,
)
from app.utils.timezone import ensure_utc, safe_zoneinfo


def _time_of_day_bucket(hour: int) -> str:
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 21:
        return "evening"
    return "night"


def _calc_rate(taken: int, missed: int, skipped: int) -> float:
    decided = taken + missed + skipped
    if decided == 0:
        return 0.0
    return round((taken / decided) * 100.0, 1)


def _fetch_patient_reminders(
    db: Session,
    patient_id: uuid.UUID,
    start_utc: datetime,
    end_utc: datetime,
) -> list[Reminder]:
    return (
        db.query(Reminder)
        .join(Prescription, Reminder.prescription_id == Prescription.id)
        .options(joinedload(Reminder.prescription).joinedload(Prescription.medicine))
        .filter(
            Prescription.patient_id == patient_id,
            Reminder.scheduled_at >= start_utc,
            Reminder.scheduled_at <= end_utc,
        )
        .order_by(Reminder.scheduled_at.asc())
        .all()
    )


def get_adherence_summary(
    db: Session,
    patient: Patient,
    start_date: date | None = None,
    end_date: date | None = None,
) -> AdherenceSummaryResponse:
    tz_name = patient.profile.timezone if patient.profile else "UTC"
    local_tz = safe_zoneinfo(tz_name)
    today_local = datetime.now(local_tz).date()

    range_end = end_date or today_local
    range_start = start_date or (range_end - timedelta(days=29))

    start_utc = datetime.combine(range_start, datetime.min.time(), tzinfo=local_tz).astimezone(timezone.utc)
    end_utc = datetime.combine(range_end, datetime.max.time(), tzinfo=local_tz).astimezone(timezone.utc)

    reminders = _fetch_patient_reminders(db, patient.id, start_utc, end_utc)

    taken_count = sum(1 for r in reminders if r.status == "taken")
    missed_count = sum(1 for r in reminders if r.status == "missed")
    skipped_count = sum(1 for r in reminders if r.status == "skipped")
    pending_count = sum(1 for r in reminders if r.status == "pending")

    # Today's counts
    today_start_utc = datetime.combine(today_local, datetime.min.time(), tzinfo=local_tz).astimezone(timezone.utc)
    today_end_utc = datetime.combine(today_local, datetime.max.time(), tzinfo=local_tz).astimezone(timezone.utc)
    today_reminders = _fetch_patient_reminders(db, patient.id, today_start_utc, today_end_utc)
    taken_today = sum(1 for r in today_reminders if r.status == "taken")
    missed_today = sum(1 for r in today_reminders if r.status == "missed")
    pending_today = sum(1 for r in today_reminders if r.status == "pending")

    # Weekly adherence (last 7 days including today)
    week_start_utc = datetime.combine(today_local - timedelta(days=6), datetime.min.time(), tzinfo=local_tz).astimezone(timezone.utc)
    week_reminders = _fetch_patient_reminders(db, patient.id, week_start_utc, today_end_utc)
    weekly_adherence = _calc_rate(
        sum(1 for r in week_reminders if r.status == "taken"),
        sum(1 for r in week_reminders if r.status == "missed"),
        sum(1 for r in week_reminders if r.status == "skipped"),
    )

    active_medicines_count = (
        db.query(Prescription)
        .filter(Prescription.patient_id == patient.id, Prescription.status == "active")
        .count()
    )

    missed_by_tod = {"morning": 0, "afternoon": 0, "evening": 0, "night": 0}
    med_buckets: dict[str, dict] = {}

    for r in reminders:
        rx = r.prescription
        med = rx.medicine if rx else None
        if r.status == "missed":
            local_hour = ensure_utc(r.scheduled_at).astimezone(local_tz).hour
            missed_by_tod[_time_of_day_bucket(local_hour)] += 1

        if med:
            key = str(med.id)
            if key not in med_buckets:
                med_buckets[key] = {
                    "medicine_id": key,
                    "medicine_name": med.name,
                    "dosage": rx.dosage if rx else "",
                    "taken": 0,
                    "missed": 0,
                    "skipped": 0,
                }
            if r.status in ("taken", "missed", "skipped"):
                med_buckets[key][r.status] += 1

    medicine_breakdown = [
        MedicineAdherenceStat(
            medicine_id=item["medicine_id"],
            medicine_name=item["medicine_name"],
            dosage=item["dosage"],
            taken=item["taken"],
            missed=item["missed"],
            skipped=item["skipped"],
            total_decided=item["taken"] + item["missed"] + item["skipped"],
            adherence_percentage=_calc_rate(item["taken"], item["missed"], item["skipped"]),
        )
        for item in sorted(med_buckets.values(), key=lambda x: x["medicine_name"].lower())
    ]

    return AdherenceSummaryResponse(
        date_range_start=range_start,
        date_range_end=range_end,
        total_scheduled=len(reminders),
        taken_count=taken_count,
        missed_count=missed_count,
        skipped_count=skipped_count,
        pending_count=pending_count,
        adherence_percentage=_calc_rate(taken_count, missed_count, skipped_count),
        weekly_adherence_percentage=weekly_adherence,
        taken_today=taken_today,
        missed_today=missed_today,
        pending_today=pending_today,
        active_medicines_count=active_medicines_count,
        missed_by_time_of_day=missed_by_tod,
        medicine_breakdown=medicine_breakdown,
    )


def get_adherence_series(
    db: Session,
    patient: Patient,
    granularity: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[AdherencePeriodPoint]:
    tz_name = patient.profile.timezone if patient.profile else "UTC"
    local_tz = safe_zoneinfo(tz_name)
    today_local = datetime.now(local_tz).date()

    range_end = end_date or today_local
    if start_date is not None:
        range_start = start_date
    elif granularity == "daily":
        range_start = range_end - timedelta(days=13)
    elif granularity == "weekly":
        range_start = range_end - timedelta(days=55)
    else:
        range_start = range_end - timedelta(days=179)

    start_utc = datetime.combine(range_start, datetime.min.time(), tzinfo=local_tz).astimezone(timezone.utc)
    end_utc = datetime.combine(range_end, datetime.max.time(), tzinfo=local_tz).astimezone(timezone.utc)
    reminders = _fetch_patient_reminders(db, patient.id, start_utc, end_utc)

    buckets: dict[date, dict[str, int]] = defaultdict(
        lambda: {"taken": 0, "missed": 0, "skipped": 0, "pending": 0}
    )

    for rem in reminders:
        local_d = ensure_utc(rem.scheduled_at).astimezone(local_tz).date()
        if granularity == "daily":
            bucket_key = local_d
        elif granularity == "weekly":
            bucket_key = local_d - timedelta(days=local_d.weekday())
        else:
            bucket_key = local_d.replace(day=1)

        if rem.status in ("taken", "missed", "skipped", "pending"):
            buckets[bucket_key][rem.status] += 1

    # Populate continuous daily/weekly/monthly keys when daily for cleaner charts
    if granularity == "daily":
        cursor = range_start
        while cursor <= range_end:
            _ = buckets[cursor]
            cursor += timedelta(days=1)

    points: list[AdherencePeriodPoint] = []
    for bucket_date in sorted(buckets.keys()):
        counts = buckets[bucket_date]
        if granularity == "daily":
            label = bucket_date.strftime("%b %d")
        elif granularity == "weekly":
            label = f"Wk {bucket_date.strftime('%b %d')}"
        else:
            label = bucket_date.strftime("%b %Y")

        decided = counts["taken"] + counts["missed"] + counts["skipped"]
        points.append(
            AdherencePeriodPoint(
                label=label,
                period_start=bucket_date,
                taken=counts["taken"],
                missed=counts["missed"],
                skipped=counts["skipped"],
                pending=counts["pending"],
                total_decided=decided,
                adherence_percentage=_calc_rate(counts["taken"], counts["missed"], counts["skipped"]),
            )
        )
    return points
