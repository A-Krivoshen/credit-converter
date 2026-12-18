import os
import sqlite3
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch

import db


class TestDb(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "rates.db")
        patcher = patch("db.db_path", return_value=self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.folder.cleanup)

    def rows(self):
        connection = sqlite3.connect(self.path)
        try:
            return connection.execute(
                "SELECT id, currency, rate, fetched_at FROM rates ORDER BY id"
            ).fetchall()
        finally:
            connection.close()

    def test_init_db_creates_table(self):
        db.init_db()
        connection = sqlite3.connect(self.path)
        try:
            info = connection.execute("PRAGMA table_info(rates)").fetchall()
        finally:
            connection.close()
        names = [item[1] for item in info]
        self.assertEqual(names, ["id", "currency", "rate", "fetched_at"])

    def test_save_rate_new_record(self):
        db.init_db()
        db.save_rate(1, "USD", 81.2)
        found = self.rows()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][0], 1)
        self.assertEqual(found[0][1], "USD")
        self.assertAlmostEqual(found[0][2], 81.2)

    def test_save_rate_update_existing(self):
        db.init_db()
        db.save_rate(1, "USD", 10.0)
        db.save_rate(1, "EUR", 20.5)
        found = self.rows()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][1], "USD")
        self.assertAlmostEqual(found[0][2], 20.5)

    def test_save_rate_date_format(self):
        db.init_db()
        before = datetime.now().strftime("%Y-%m-%d %H:%M")
        db.save_rate(1, "USD", 10.0)
        after = datetime.now().strftime("%Y-%m-%d %H:%M")
        saved = self.rows()[0][3]
        self.assertRegex(saved, r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
        self.assertIn(saved, (before, after))

    def test_save_rate_multiple_currencies(self):
        db.init_db()
        db.save_rate(1, "USD", 80.0)
        db.save_rate(2, "EUR", 90.0)
        db.save_rate(3, "JPY", 0.55)
        found = self.rows()
        self.assertEqual([item[1] for item in found], ["USD", "EUR", "JPY"])
        self.assertAlmostEqual(found[2][2], 0.55)

    def test_save_rate_edge_cases(self):
        db.init_db()
        samples = (
            (1, "ZERO", 0.0),
            (2, "NEG", -3.5),
            (3, "TINY", 0.000001),
            (4, "BIG", 1000000000.0),
        )
        for item in samples:
            db.save_rate(item[0], item[1], item[2])
        found = self.rows()
        self.assertEqual(len(found), 4)
        for index, item in enumerate(samples):
            self.assertAlmostEqual(found[index][2], item[2])

    def test_save_rate_database_connection_error(self):
        with patch("db.sqlite3.connect", side_effect=sqlite3.OperationalError("no db")):
            with self.assertRaises(Exception) as caught:
                db.save_rate(1, "USD", 80.0)
        self.assertIn("Не удалось записать курс", str(caught.exception))

    def test_save_rate_commit_error(self):
        class BadConnection:
            def cursor(self):
                return self

            def execute(self, query, params=None):
                return None

            def commit(self):
                raise sqlite3.OperationalError("commit failed")

            def close(self):
                return None

        with patch("db.sqlite3.connect", return_value=BadConnection()):
            with self.assertRaises(Exception) as caught:
                db.save_rate(1, "USD", 80.0)
        self.assertIn("Не удалось записать курс", str(caught.exception))

    def test_save_rate_parameter_types(self):
        db.init_db()
        db.save_rate(10, "USD", 80)
        db.save_rate(11, "EUR", 90.5)
        found = self.rows()
        self.assertEqual(found[0][0], 10)
        self.assertIsInstance(found[0][1], str)
        self.assertAlmostEqual(found[0][2], 80.0)
        self.assertAlmostEqual(found[1][2], 90.5)
        self.assertIsInstance(db.get_saved_rate("USD"), float)

    def test_save_rate_sql_injection_protection(self):
        db.init_db()
        bad_name = "USD'; DROP TABLE rates; --"
        db.save_rate(1, bad_name, 15.0)
        connection = sqlite3.connect(self.path)
        try:
            tables = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        finally:
            connection.close()
        self.assertIn(("rates",), tables)
        self.assertAlmostEqual(db.get_saved_rate(bad_name), 15.0)

    def test_get_saved_rate_success(self):
        db.init_db()
        db.save_rate(1, "USD", 81.2)
        self.assertAlmostEqual(db.get_saved_rate("USD"), 81.2)

    def test_get_saved_rate_default_currency(self):
        # В окне целевая валюта по умолчанию USD.
        db.init_db()
        db.save_rate(1, "USD", 80.0)
        self.assertAlmostEqual(db.get_saved_rate("USD"), 80.0)

    def test_get_saved_rate_nonexistent_currency(self):
        db.init_db()
        db.save_rate(1, "EUR", 90.0)
        self.assertEqual(db.get_saved_rate("USD"), 0.0)

    def test_get_saved_rate_empty_database(self):
        db.init_db()
        self.assertEqual(self.rows(), [])
        self.assertEqual(db.get_saved_rate("USD"), 0.0)

    def test_get_saved_rate_multiple_currencies(self):
        db.init_db()
        db.save_rate(1, "USD", 80.0)
        db.save_rate(2, "EUR", 90.0)
        db.save_rate(3, "JPY", 0.55)
        self.assertAlmostEqual(db.get_saved_rate("USD"), 80.0)
        self.assertAlmostEqual(db.get_saved_rate("EUR"), 90.0)
        self.assertAlmostEqual(db.get_saved_rate("JPY"), 0.55)

    def test_get_saved_rate_case_sensitivity(self):
        db.init_db()
        db.save_rate(1, "USD", 80.0)
        self.assertAlmostEqual(db.get_saved_rate("USD"), 80.0)
        self.assertEqual(db.get_saved_rate("usd"), 0.0)
        self.assertEqual(db.get_saved_rate("Usd"), 0.0)

    def test_get_saved_rate_sql_injection_protection(self):
        db.init_db()
        db.save_rate(1, "USD", 80.0)
        bad_name = "' OR 1=1 --"
        self.assertEqual(db.get_saved_rate(bad_name), 0.0)
        self.assertEqual(len(self.rows()), 1)

    def test_get_saved_rate_database_connection_error(self):
        with patch("db.sqlite3.connect", side_effect=sqlite3.OperationalError("no db")):
            with self.assertRaises(Exception) as caught:
                db.get_saved_rate("USD")
        self.assertIn("Не удалось прочитать курс", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
