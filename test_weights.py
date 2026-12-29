"""Tests for weights.py. Each test name contains the requirement it checks."""

import unittest

from weights import calculate_net, check_net, format_weight, parse_weight


class TestWeights(unittest.TestCase):

    def test_BOX_01_net_is_gross_minus_tare(self):
        self.assertEqual(calculate_net(12500, 400), 12100)

    def test_BOX_02_accepts_comma(self):
        self.assertEqual(parse_weight("12,5"), 12500)

    def test_BOX_02_accepts_point(self):
        self.assertEqual(parse_weight("12.5"), 12500)

    def test_BOX_02_accepts_whole_number(self):
        self.assertEqual(parse_weight("12"), 12000)

    def test_BOX_02_accepts_two_decimals_exactly(self):
        self.assertEqual(parse_weight("0,29"), 290)

    def test_BOX_02_ignores_spaces_around_the_number(self):
        self.assertEqual(parse_weight(" 12,50 "), 12500)

    def test_BOX_03_rejects_zero_net_weight(self):
        self.assertIn("null oder negativ", check_net(0))

    def test_BOX_03_rejects_negative_net_weight(self):
        self.assertIn("null oder negativ", check_net(-10))

    def test_BOX_03_accepts_smallest_positive_net_weight(self):
        self.assertIsNone(check_net(10))

    def test_BOX_04_rejects_invalid_numbers(self):
        invalid_texts = ["", " ", "abc", "12kg", "12,", ",5", "-5", "nan", "1e2", "1 2"]
        for text in invalid_texts:
            with self.subTest(text=text):
                self.assertIsNone(parse_weight(text))

    def test_BOX_04_rejects_more_than_two_decimals(self):
        for text in ["1.248", "1,248", "1.234,5", "1,234.50"]:
            with self.subTest(text=text):
                self.assertIsNone(parse_weight(text))

    def test_BOX_09_shows_weight_with_two_decimals(self):
        self.assertEqual(format_weight(12500), "12,50 kg")
        self.assertEqual(format_weight(290), "0,29 kg")

    def test_BOX_11_accepts_exactly_50_kg(self):
        self.assertIsNone(check_net(50000))

    def test_BOX_11_rejects_more_than_50_kg(self):
        self.assertIn("über 50 kg", check_net(50010))


if __name__ == "__main__":
    unittest.main()
