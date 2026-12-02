"""MedicationLog SQLAlchemy model."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MedicationLog(Base):
    __tablename__ = "medication_logs"
    __table_args__ = (
        CheckConstraint("action IN ('taken', 'missed', 'skipped', 'snoozed')", name="ck_medication_logs_action"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reminder_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("reminders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    action_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True, default="")

    reminder: Mapped["Reminder"] = relationship("Reminder", back_populates="logs")
    patient: Mapped["Patient"] = relationship("Patient", back_populates="medication_logs")
