"""Timezone helpers ensuring UTC storage and safe local conversion."""

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def safe_zoneinfo(tz_name: str | None) -> ZoneInfo:
    if not tz_name:
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def local_date_time_to_utc(target_date: date, hhmm: str, tz_name: str | None = "UTC") -> datetime:
    hour_str, minute_str = hhmm.split(":", 1)
    local_tz = safe_zoneinfo(tz_name)
    local_dt = datetime.combine(target_date, time(int(hour_str), int(minute_str)), tzinfo=local_tz)
    return local_dt.astimezone(timezone.utc)


def utc_to_local_str(dt: datetime, tz_name: str | None = "UTC", fmt: str = "%I:%M %p") -> str:
    local_tz = safe_zoneinfo(tz_name)
    return ensure_utc(dt).astimezone(local_tz).strftime(fmt)
