"""Tests for database.py. Each test name contains the requirement it checks."""

import contextlib
import os
import sqlite3
import tempfile
import unittest
from datetime import date, datetime

import database

EARLY = datetime(2026, 12, 27, 10, 0)
LATE = datetime(2026, 12, 27, 15, 0)
NIGHT = datetime(2026, 12, 28, 2, 0)


def open_database(path):
    """Open a database that is ready to use, like after a program start."""
    db = database.connect(path)
    database.create_tables(db)
    database.add_example_products(db, EARLY)
    return db


class TestDatabaseInMemory(unittest.TestCase):

    def setUp(self):
        self.db = open_database(":memory:")
        self.addCleanup(self.db.close)
        self.screws, self.pipe, self.mugs = database.get_products(self.db)

    def add_full_pallet(self, now):
        """Open a pallet with one box, close it and return its row."""
        pallet_id = database.open_pallet(self.db, now)
        database.save_box(self.db, pallet_id, self.screws, 10400, now)
        database.close_pallet(self.db, pallet_id, now)
        return self.get_pallet(pallet_id)

    def get_pallet(self, pallet_id):
        return self.db.execute("SELECT * FROM pallets WHERE id = ?", (pallet_id,)).fetchone()

    def count_rows(self, table):
        return self.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def test_BOX_08_every_box_gets_its_own_id(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        first = database.save_box(self.db, pallet_id, self.screws, 10000, EARLY)
        second = database.save_box(self.db, pallet_id, self.screws, 10000, EARLY)
        self.assertEqual((first, second), (1, 2))

    def test_BOX_09_totals_count_boxes_and_add_net_weights(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        self.assertEqual(database.get_pallet_totals(self.db, pallet_id), (0, 0))
        database.save_box(self.db, pallet_id, self.screws, 10400, EARLY)
        database.save_box(self.db, pallet_id, self.pipe, 5350, EARLY)
        self.assertEqual(database.get_pallet_totals(self.db, pallet_id), (2, 15000))

    def test_BOX_10_box_has_exactly_one_product(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        database.save_box(self.db, pallet_id, self.pipe, 10000, EARLY)
        box = self.db.execute("SELECT * FROM boxes").fetchone()
        self.assertEqual(box["product_id"], self.pipe["id"])

    def test_BOX_10_box_without_known_product_is_refused(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        for product_id in [None, 999]:
            with self.subTest(product_id=product_id):
                product = {"id": product_id, "tare_g": 400}
                with self.assertRaises(sqlite3.IntegrityError):
                    database.save_box(self.db, pallet_id, product, 10000, EARLY)

    def test_BOX_12_every_product_has_its_own_tare(self):
        tares = {row["name"]: row["tare_g"] for row in database.get_products(self.db)}
        expected = {"Schrauben": 400, "Rohr 20 mm": 350, "Tassen mit Logo": 500}
        self.assertEqual(tares, expected)

    def test_BOX_12_net_weight_uses_tare_of_the_product(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        for product in [self.screws, self.pipe, self.mugs]:
            database.save_box(self.db, pallet_id, product, 10000, EARLY)
        boxes = self.db.execute("SELECT * FROM boxes ORDER BY id").fetchall()
        self.assertEqual([box["net_g"] for box in boxes], [9600, 9650, 9500])

    def test_PAL_01_closing_saves_label_with_id_count_and_weight(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        database.save_box(self.db, pallet_id, self.screws, 10400, EARLY)
        database.save_box(self.db, pallet_id, self.pipe, 5350, EARLY)
        text = database.close_pallet(self.db, pallet_id, EARLY)
        label = self.db.execute("SELECT * FROM labels").fetchone()
        self.assertEqual(label["pallet_id"], pallet_id)
        self.assertEqual(label["box_count"], 2)
        self.assertEqual(label["total_net_g"], 15000)
        self.assertEqual(label["text"], text)
        self.assertIn("2026-12-27-F-001", text)

    def test_PAL_01_number_status_and_label_are_saved_together_or_not_at_all(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        database.save_box(self.db, pallet_id, self.screws, 10000, EARLY)
        # Without the table, saving the label fails after the pallet was updated.
        self.db.execute("DROP TABLE labels")
        with self.assertRaises(sqlite3.OperationalError):
            database.close_pallet(self.db, pallet_id, EARLY)
        pallet = self.get_pallet(pallet_id)
        self.assertEqual(pallet["status"], "open")
        self.assertIsNone(pallet["code"])
        self.assertIsNone(pallet["closed_at"])

    def test_PAL_02_counts_boxes_for_each_product(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        for product in [self.screws, self.mugs, self.screws]:
            database.save_box(self.db, pallet_id, product, 10000, EARLY)
        counts = database.get_product_counts(self.db, pallet_id)
        self.assertEqual(counts, [("Schrauben", 2), ("Tassen mit Logo", 1)])

    def test_PAL_03_empty_pallet_is_not_closed(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        self.assertIsNone(database.close_pallet(self.db, pallet_id, EARLY))
        self.assertEqual(self.get_pallet(pallet_id)["status"], "open")
        self.assertEqual(self.count_rows("labels"), 0)

    def test_PAL_04_pallet_gets_its_id_only_when_closed(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        database.save_box(self.db, pallet_id, self.screws, 10000, EARLY)
        self.assertIsNone(self.get_pallet(pallet_id)["code"])
        database.close_pallet(self.db, pallet_id, EARLY)
        self.assertEqual(self.get_pallet(pallet_id)["code"], "2026-12-27-F-001")

    def test_PAL_05_number_counts_up_and_starts_at_1_in_each_shift(self):
        times = [EARLY, EARLY, LATE, NIGHT, NIGHT]
        codes = [self.add_full_pallet(now)["code"] for now in times]
        expected = [
            "2026-12-27-F-001",
            "2026-12-27-F-002",
            "2026-12-27-S-001",
            "2026-12-27-N-001",
            "2026-12-27-N-002",
        ]
        self.assertEqual(codes, expected)

    def test_PAL_09_next_shift_continues_the_open_pallet(self):
        pallet_id = database.open_pallet(self.db, EARLY)
        database.save_box(self.db, pallet_id, self.screws, 10000, EARLY)
        self.assertEqual(database.get_open_pallet(self.db)["id"], pallet_id)
        database.save_box(self.db, pallet_id, self.screws, 10000, LATE)
        database.close_pallet(self.db, pallet_id, LATE)
        self.assertEqual(self.get_pallet(pallet_id)["code"], "2026-12-27-S-001")
        self.assertEqual(database.get_pallet_totals(self.db, pallet_id)[0], 2)
        self.assertIsNone(database.get_open_pallet(self.db))

    def test_BOX_06_box_is_not_saved_on_closed_pallet(self):
        pallet = self.add_full_pallet(EARLY)
        with self.assertRaises(ValueError):
            database.save_box(self.db, pallet["id"], self.screws, 10000, EARLY)
        self.assertEqual(self.count_rows("boxes"), 1)

    def test_PAL_13_second_open_returns_the_pallet_that_is_already_open(self):
        first = database.open_pallet(self.db, EARLY)
        second = database.open_pallet(self.db, LATE)
        self.assertEqual(second, first)
        self.assertEqual(self.count_rows("pallets"), 1)

    def test_PAL_13_new_pallet_can_be_opened_after_closing(self):
        closed = self.add_full_pallet(EARLY)
        new_id = database.open_pallet(self.db, EARLY)
        self.assertNotEqual(new_id, closed["id"])

    def test_PAL_14_closed_pallet_is_not_closed_again(self):
        before = self.add_full_pallet(EARLY)
        with self.assertRaises(ValueError):
            database.close_pallet(self.db, before["id"], LATE)
        self.assertEqual(tuple(self.get_pallet(before["id"])), tuple(before))
        self.assertEqual(self.count_rows("labels"), 1)

    def test_PAL_14_next_pallet_works_after_a_second_close(self):
        first = self.add_full_pallet(EARLY)
        with contextlib.suppress(ValueError):
            database.close_pallet(self.db, first["id"], EARLY)
        second = self.add_full_pallet(EARLY)
        self.assertEqual(self.get_pallet(first["id"])["code"], "2026-12-27-F-001")
        self.assertEqual(second["code"], "2026-12-27-F-002")

    def test_DAT_01_closing_keeps_pallet_and_boxes(self):
        self.add_full_pallet(EARLY)
        self.add_full_pallet(EARLY)
        for table in ["pallets", "boxes", "labels"]:
            with self.subTest(table=table):
                self.assertEqual(self.count_rows(table), 2)

    def test_DAT_01_program_has_no_delete_command(self):
        with open(database.__file__, encoding="utf-8") as file:
            source = file.read()
        for command in ["DELETE FROM", "DROP TABLE", "REPLACE INTO"]:
            with self.subTest(command=command):
                self.assertNotIn(command, source)

    def test_DAT_03_every_record_has_date_and_time(self):
        self.add_full_pallet(LATE)
        columns = [
            ("products", "created_at", "2026-12-27T10:00:00"),
            ("pallets", "opened_at", "2026-12-27T15:00:00"),
            ("pallets", "closed_at", "2026-12-27T15:00:00"),
            ("boxes", "created_at", "2026-12-27T15:00:00"),
            ("labels", "created_at", "2026-12-27T15:00:00"),
        ]
        for table, column, expected in columns:
            with self.subTest(table=table, column=column):
                row = self.db.execute(f"SELECT {column} FROM {table}").fetchone()
                self.assertEqual(row[column], expected)


class TestDatabaseFile(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "test.db")

    def open_file(self):
        db = open_database(self.path)
        self.addCleanup(db.close)
        return db

    def test_BOX_06_box_is_saved_immediately(self):
        db = self.open_file()
        pallet_id = database.open_pallet(db, EARLY)
        product = database.get_products(db)[0]
        database.save_box(db, pallet_id, product, 10000, EARLY)
        # A second connection only sees data that is really saved.
        other = self.open_file()
        self.assertEqual(database.get_pallet_totals(other, pallet_id), (1, 9600))

    def test_PAL_05_number_continues_after_restart(self):
        db = self.open_file()
        pallet_id = database.open_pallet(db, EARLY)
        product = database.get_products(db)[0]
        database.save_box(db, pallet_id, product, 10000, EARLY)
        database.close_pallet(db, pallet_id, EARLY)
        db.close()
        db = self.open_file()
        number = database.get_next_number(db, date(2026, 12, 27), "F")
        self.assertEqual(number, 2)

    def test_DAT_02_data_is_still_there_after_restart(self):
        db = self.open_file()
        pallet_id = database.open_pallet(db, EARLY)
        product = database.get_products(db)[0]
        database.save_box(db, pallet_id, product, 10000, EARLY)
        db.close()
        db = self.open_file()
        self.assertEqual(database.get_open_pallet(db)["id"], pallet_id)
        self.assertEqual(database.get_pallet_totals(db, pallet_id), (1, 9600))
        self.assertEqual(len(database.get_products(db)), 3)


if __name__ == "__main__":
    unittest.main()
