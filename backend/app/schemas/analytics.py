"""Analytics and adherence summary schemas."""

from datetime import date
from pydantic import BaseModel


class AdherencePeriodPoint(BaseModel):
    label: str
    period_start: date
    taken: int
    missed: int
    skipped: int
    pending: int
    total_decided: int
    adherence_percentage: float


class MedicineAdherenceStat(BaseModel):
    medicine_id: str
    medicine_name: str
    dosage: str
    taken: int
    missed: int
    skipped: int
    total_decided: int
    adherence_percentage: float


class AdherenceSummaryResponse(BaseModel):
    date_range_start: date
    date_range_end: date
    total_scheduled: int
    taken_count: int
    missed_count: int
    skipped_count: int
    pending_count: int
    adherence_percentage: float
    weekly_adherence_percentage: float
    taken_today: int
    missed_today: int
    pending_today: int
    active_medicines_count: int
    missed_by_time_of_day: dict[str, int]
    medicine_breakdown: list[MedicineAdherenceStat]
