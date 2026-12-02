"""MediPal CLI utility reusing the shared backend service layer."""

import argparse
import uuid

from app.database import SessionLocal
from app.models.patient import Patient
from app.services import adherence_service, medicine_service, reminder_service
from app.workers.reminder_worker import run_once


def main() -> None:
    parser = argparse.ArgumentParser(description="MediPal Smart Medicine Reminder CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list-medicines", help="List medicines for a patient UUID")
    p_list.add_argument("--patient-id", required=True)

    p_today = sub.add_parser("today-reminders", help="List today's reminders for a patient UUID")
    p_today.add_argument("--patient-id", required=True)

    p_summary = sub.add_parser("adherence", help="Show adherence summary for a patient UUID")
    p_summary.add_argument("--patient-id", required=True)

    sub.add_parser("run-worker-once", help="Run one reminder worker scheduling/notification cycle")

    args = parser.parse_args()

    if args.command == "run-worker-once":
        stats = run_once()
        print(f"Worker cycle stats: {stats}")
        return

    db = SessionLocal()
    try:
        pid = uuid.UUID(args.patient_id)
        if args.command == "list-medicines":
            meds = medicine_service.list_medicines(db, pid)
            for m in meds:
                print(f"- {m.name} ({m.type}): {m.instructions}")
        elif args.command == "today-reminders":
            patient = db.query(Patient).filter(Patient.id == pid).first()
            if not patient:
                print("Patient not found.")
                return
            rems = reminder_service.list_today_reminders(db, patient)
            for r in rems:
                print(f"- {r.medicine_name} {r.dosage} @ {r.scheduled_at.isoformat()} [{r.status}]")
        elif args.command == "adherence":
            patient = db.query(Patient).filter(Patient.id == pid).first()
            if not patient:
                print("Patient not found.")
                return
            s = adherence_service.get_adherence_summary(db, patient)
            print(
                f"Adherence: {s.adherence_percentage}% (7-day: {s.weekly_adherence_percentage}%) | "
                f"Taken={s.taken_count}, Missed={s.missed_count}, Skipped={s.skipped_count}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
