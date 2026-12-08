# P3 - Section 4: Testing and Quality Evidence
# Muneer Bradost - Team 5
# Lost item report backend tests
# Developed with AI assistance

import sqlite3
import unittest
from datetime import date, timedelta
from pathlib import Path

from lostfound.routes.reports import create_report


class TestReports(unittest.TestCase):

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("PRAGMA foreign_keys = ON")

        schema = Path(__file__).resolve().parent.parent / "schema.sql"
        self.conn.executescript(schema.read_text(encoding="utf-8"))

        self.conn.execute(
            "INSERT INTO Users (net_id, password, name, role) "
            "VALUES (?, ?, ?, ?)",
            ("student1", "test123", "Test Student", "STUDENT")
        )
        self.conn.commit()

        self.today = date.today().isoformat()

    def report_count(self):
        return self.conn.execute(
            "SELECT COUNT(*) FROM Report"
        ).fetchone()[0]

    def test_valid_report(self):
        report_id = create_report(
            self.conn, "student1", "Laptop",
            "Electronics", "Black laptop", self.today
        )

        row = self.conn.execute(
            "SELECT net_id, item_name, category, description, "
            "date_lost, status FROM Report WHERE report_id = ?",
            (report_id,)
        ).fetchone()

        self.assertEqual(
            row,
            ("student1", "Laptop", "Electronics",
             "Black laptop", self.today, "OPEN")
        )
        self.assertEqual(self.report_count(), 1)

    def test_missing_net_id(self):
        with self.assertRaises(ValueError):
            create_report(
                self.conn, "", "Laptop",
                "Electronics", "Black laptop", self.today
            )
        self.assertEqual(self.report_count(), 0)

    def test_empty_item_name(self):
        with self.assertRaises(ValueError):
            create_report(
                self.conn, "student1", "",
                "Electronics", "Black laptop", self.today
            )
        self.assertEqual(self.report_count(), 0)

    def test_whitespace_item_name(self):
        with self.assertRaises(ValueError):
            create_report(
                self.conn, "student1", "   ",
                "Electronics", "Black laptop", self.today
            )
        self.assertEqual(self.report_count(), 0)

    def test_missing_category(self):
        with self.assertRaises(ValueError):
            create_report(
                self.conn, "student1", "Laptop",
                "", "Black laptop", self.today
            )
        self.assertEqual(self.report_count(), 0)

    def test_missing_date(self):
        with self.assertRaises(ValueError):
            create_report(
                self.conn, "student1", "Laptop",
                "Electronics", "Black laptop", ""
            )
        self.assertEqual(self.report_count(), 0)

    def test_invalid_date(self):
        with self.assertRaises(ValueError):
            create_report(
                self.conn, "student1", "Laptop",
                "Electronics", "Black laptop", "2026-02-30"
            )
        self.assertEqual(self.report_count(), 0)

    def test_future_date(self):
        tomorrow = (date.today() + timedelta(days=1)).isoformat()

        with self.assertRaises(ValueError):
            create_report(
                self.conn, "student1", "Laptop",
                "Electronics", "Black laptop", tomorrow
            )
        self.assertEqual(self.report_count(), 0)

    def test_past_date(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()

        create_report(
            self.conn, "student1", "Laptop",
            "Electronics", "Black laptop", yesterday
        )
        self.assertEqual(self.report_count(), 1)

    def test_unknown_user(self):
        with self.assertRaises(sqlite3.IntegrityError):
            create_report(
                self.conn, "unknown_user", "Laptop",
                "Electronics", "Black laptop", self.today
            )
        self.assertEqual(self.report_count(), 0)

    def test_optional_description(self):
        create_report(
            self.conn, "student1", "Laptop",
            "Electronics", "", self.today
        )
        self.assertEqual(self.report_count(), 1)


if __name__ == "__main__":
    unittest.main()