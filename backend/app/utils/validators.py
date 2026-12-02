"""Input validators for schedules, time strings, and medicine data."""

import re

TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def validate_hhmm_list(times: list[str]) -> list[str]:
    if not times:
        raise ValueError("At least one scheduled time is required.")
    normalized: list[str] = []
    for raw in times:
        val = raw.strip()
        if not TIME_PATTERN.match(val):
            raise ValueError(f"Invalid time format '{raw}'. Expected HH:MM in 24-hour format.")
        if val not in normalized:
            normalized.append(val)
    return sorted(normalized)


def validate_days_of_week(days: list[int]) -> list[int]:
    normalized: list[int] = []
    for day in days:
        if day < 0 or day > 6:
            raise ValueError("Days of week must be integers between 0 (Monday) and 6 (Sunday).")
        if day not in normalized:
            normalized.append(day)
    return sorted(normalized)
