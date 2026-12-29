"""Tests for shifts.py. Each test name contains the requirement it checks."""

import unittest
from datetime import date, datetime

from shifts import build_pallet_code, get_shift, get_shift_date


class TestShifts(unittest.TestCase):

    def test_PAL_04_builds_id_from_date_shift_and_number(self):
        code = build_pallet_code(date(2026, 12, 27), "F", 1)
        self.assertEqual(code, "2026-12-27-F-001")

    def test_PAL_04_writes_number_with_three_digits(self):
        code = build_pallet_code(date(2026, 1, 5), "S", 42)
        self.assertEqual(code, "2026-01-05-S-042")

    def test_PAL_10_night_before_midnight_uses_same_day(self):
        now = datetime(2026, 12, 27, 23, 30)
        self.assertEqual(get_shift_date(now), date(2026, 12, 27))

    def test_PAL_10_night_after_midnight_uses_previous_day(self):
        now = datetime(2026, 12, 28, 2, 0)
        self.assertEqual(get_shift_date(now), date(2026, 12, 27))

    def test_PAL_10_night_over_new_year_uses_previous_year(self):
        now = datetime(2027, 1, 1, 5, 59)
        self.assertEqual(get_shift_date(now), date(2026, 12, 31))

    def test_PAL_10_early_shift_uses_same_day(self):
        now = datetime(2026, 12, 28, 6, 0)
        self.assertEqual(get_shift_date(now), date(2026, 12, 28))

    def test_PAL_12_shift_at_each_border(self):
        cases = [
            (5, 59, "N"),
            (6, 0, "F"),
            (13, 59, "F"),
            (14, 0, "S"),
            (21, 59, "S"),
            (22, 0, "N"),
            (0, 0, "N"),
        ]
        for hour, minute, expected in cases:
            with self.subTest(hour=hour, minute=minute):
                now = datetime(2026, 12, 27, hour, minute)
                self.assertEqual(get_shift(now), expected)


if __name__ == "__main__":
    unittest.main()
