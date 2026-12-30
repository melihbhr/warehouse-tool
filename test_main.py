"""Tests for main.py. Each test name contains the requirement it checks.

The keyboard is simulated, and every test uses its own temporary database.
"""

import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch

import database
import main


class TestMain(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "test.db")

    def run_program(self, *answers):
        """Run the program with these typed answers and return the screen text."""
        screen = io.StringIO()
        with patch("builtins.input", side_effect=answers) as fake_input:
            with contextlib.redirect_stdout(screen):
                main.main(self.path)
        # Every answer was used, so the program asked exactly this often.
        self.assertEqual(fake_input.call_count, len(answers))
        return screen.getvalue()

    def read_rows(self, table):
        """Return all rows of a table after the program has ended."""
        db = database.connect(self.path)
        rows = db.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
        db.close()
        return rows

    def test_BOX_02_weight_with_comma_or_point_is_saved(self):
        self.run_program("1", "10,4", "10.4", "ende")
        self.assertEqual([box["gross_g"] for box in self.read_rows("boxes")], [10400, 10400])

    def test_BOX_05_invalid_number_shows_reason_and_asks_again(self):
        screen = self.run_program("1", "abc", "1.248", "10,40", "ende")
        self.assertEqual(screen.count("Ungültige Eingabe"), 2)
        self.assertEqual(len(self.read_rows("boxes")), 1)

    def test_BOX_05_empty_box_shows_reason_and_asks_again(self):
        screen = self.run_program("1", "0,40", "10,40", "ende")
        self.assertIn("Nettogewicht ist null oder negativ", screen)
        self.assertEqual(len(self.read_rows("boxes")), 1)

    def test_BOX_05_heavy_box_shows_reason_and_asks_again(self):
        screen = self.run_program("1", "50,41", "50,40", "ende")
        self.assertIn("Nettogewicht ist über 50 kg", screen)
        self.assertEqual(len(self.read_rows("boxes")), 1)

    def test_BOX_05_rejected_box_does_not_open_a_pallet(self):
        self.run_program("1", "abc", "0", "ende")
        self.assertEqual(self.read_rows("pallets"), [])

    def test_BOX_07_asks_for_next_weight_after_saving(self):
        self.run_program("1", "10", "11", "12", "ende")
        self.assertEqual(len(self.read_rows("boxes")), 3)

    def test_BOX_09_shows_box_id_net_weight_and_pallet_totals(self):
        screen = self.run_program("1", "10,40", "5,40", "ende")
        self.assertIn("Karton 1 gespeichert: Netto 10,00 kg", screen)
        self.assertIn("Palette: Anzahl Kartons 1, Netto gesamt 10,00 kg", screen)
        self.assertIn("Karton 2 gespeichert: Netto 5,00 kg", screen)
        self.assertIn("Palette: Anzahl Kartons 2, Netto gesamt 15,00 kg", screen)

    def test_BOX_10_product_list_is_shown_with_numbers(self):
        screen = self.run_program("ende")
        self.assertIn("1: Schrauben", screen)
        self.assertIn("2: Rohr 20 mm", screen)
        self.assertIn("3: Tassen mit Logo", screen)

    def test_BOX_10_invalid_product_shows_reason_and_asks_again(self):
        screen = self.run_program("0", "4", "abc", "", "2", "10", "ende")
        self.assertEqual(screen.count("Ungültiges Produkt"), 4)
        self.assertEqual(self.read_rows("boxes")[0]["product_id"], 2)

    def test_BOX_10_product_stays_selected_until_it_is_changed(self):
        self.run_program("1", "10", "10", "produkt", "3", "10", "ende")
        self.assertEqual([box["product_id"] for box in self.read_rows("boxes")], [1, 1, 3])

    def test_BOX_12_new_product_uses_its_own_tare(self):
        self.run_program("1", "10", "produkt", "3", "10", "ende")
        self.assertEqual([box["net_g"] for box in self.read_rows("boxes")], [9600, 9500])

    def test_PAL_01_fertig_closes_pallet_and_shows_label(self):
        screen = self.run_program("1", "10,40", "fertig", "ende")
        pallet = self.read_rows("pallets")[0]
        self.assertEqual(pallet["status"], "closed")
        self.assertIn(f"Palette: {pallet['code']}", screen)
        self.assertIn(self.read_rows("labels")[0]["text"], screen)

    def test_PAL_01_commands_ignore_case_and_spaces(self):
        self.run_program("1", "10", " PRODUKT ", " 2 ", "10", "  Fertig", "ENDE ")
        self.assertEqual([box["product_id"] for box in self.read_rows("boxes")], [1, 2])
        self.assertEqual(self.read_rows("pallets")[0]["status"], "closed")

    def test_PAL_03_fertig_on_empty_pallet_warns_and_continues(self):
        screen = self.run_program("1", "fertig", "10", "ende")
        self.assertIn("Die Palette ist leer", screen)
        self.assertEqual(self.read_rows("labels"), [])
        self.assertEqual(len(self.read_rows("boxes")), 1)

    def test_PAL_04_next_box_after_fertig_goes_on_a_new_pallet(self):
        self.run_program("1", "10", "fertig", "10", "ende")
        self.assertEqual([box["pallet_id"] for box in self.read_rows("boxes")], [1, 2])

    def test_PAL_09_open_pallet_is_shown_and_continued_after_restart(self):
        first = self.run_program("1", "10,40", "ende")
        self.assertNotIn("Offene Palette gefunden", first)
        self.assertIn("Die offene Palette bleibt gespeichert", first)
        second = self.run_program("1", "10,40", "ende")
        self.assertIn("Offene Palette gefunden", second)
        self.assertIn("Anzahl Kartons 1, Netto gesamt 10,00 kg", second)
        self.assertIn("Anzahl Kartons 2, Netto gesamt 20,00 kg", second)
        self.assertEqual(len(self.read_rows("pallets")), 1)

    def test_DAT_02_database_file_is_in_the_project_folder(self):
        project_folder = os.path.dirname(os.path.abspath(main.__file__))
        self.assertEqual(str(main.DATABASE_PATH), os.path.join(project_folder, "warehouse.db"))


if __name__ == "__main__":
    unittest.main()
