"""Export all SQLAlchemy models for metadata registration."""

from app.models.ai_insight import AIInsight
from app.models.caregiver import Caregiver, CaregiverPatient
from app.models.medication_log import MedicationLog
from app.models.medicine import Medicine
from app.models.notification import Notification
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.models.reminder import Reminder
from app.models.user import Profile

__all__ = [
    "Profile",
    "Patient",
    "Caregiver",
    "CaregiverPatient",
    "Medicine",
    "Prescription",
    "Reminder",
    "MedicationLog",
    "Notification",
    "AIInsight",
]
