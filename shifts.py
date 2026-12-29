"""Shift, shift date and pallet ID. No database, no screen output."""

from datetime import timedelta

EARLY_START_HOUR = 6
LATE_START_HOUR = 14
NIGHT_START_HOUR = 22


def get_shift(now):
    """Return the shift letter F, S or N for a date and time."""
    if EARLY_START_HOUR <= now.hour < LATE_START_HOUR:
        return "F"
    if LATE_START_HOUR <= now.hour < NIGHT_START_HOUR:
        return "S"
    return "N"


def get_shift_date(now):
    """Return the date on which the current shift started."""
    # Between midnight and 06:00 the night shift of the previous day is running.
    if now.hour < EARLY_START_HOUR:
        return now.date() - timedelta(days=1)
    return now.date()


def build_pallet_code(shift_date, shift, number):
    """Return the pallet ID, for example "2026-12-27-F-001"."""
    return f"{shift_date.isoformat()}-{shift}-{number:03d}"
