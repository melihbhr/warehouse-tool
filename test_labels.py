"""Tests for labels.py. Each test name contains the requirement it checks."""

import unittest

from labels import build_label


class TestLabels(unittest.TestCase):

    def setUp(self):
        product_counts = [("Schrauben", 2), ("Rohr 20 mm", 1)]
        text = build_label("2026-12-27-F-001", 3, 25500, product_counts)
        self.lines = text.split("\n")

    def test_PAL_01_label_shows_id_box_count_and_total_net(self):
        self.assertIn("Palette: 2026-12-27-F-001", self.lines)
        self.assertIn("Anzahl Kartons: 3", self.lines)
        self.assertIn("Nettogewicht gesamt: 25,50 kg", self.lines)

    def test_PAL_02_label_lists_each_product_with_box_count(self):
        self.assertIn("  Schrauben: 2", self.lines)
        self.assertIn("  Rohr 20 mm: 1", self.lines)


if __name__ == "__main__":
    unittest.main()
