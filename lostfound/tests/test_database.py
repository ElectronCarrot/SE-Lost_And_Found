
# P3 - Section 4: Testing and Quality Evidence
# Muneer Bradost - Team 5
# Database constraint tests
# Developed with AI assistance

import sqlite3
import unittest
from pathlib import Path


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("PRAGMA foreign_keys = ON")

        schema = Path(__file__).resolve().parent.parent / "schema.sql"
        self.conn.executescript(schema.read_text(encoding="utf-8"))

    def add_user(self, net_id="student1", role="STUDENT"):
        self.conn.execute(
            "INSERT INTO Users (net_id, password, name, role) "
            "VALUES (?, ?, ?, ?)",
            (net_id, "test123", "Test User", role)
        )

    def add_item(self):
        self.add_user("employee1", "EMPLOYEE")
        cursor = self.conn.execute(
            "INSERT INTO Items (name, category, date_found, registered_by) "
            "VALUES (?, ?, ?, ?)",
            ("Wallet", "Personal", "2026-12-05", "employee1")
        )
        return cursor.lastrowid

    # DB-01: Valid student
    def test_01_valid_student(self):
        self.add_user()
        result = self.conn.execute(
            "SELECT role FROM Users WHERE net_id = ?",
            ("student1",)
        ).fetchone()
        self.assertEqual(result[0], "STUDENT")

    # DB-02: Valid employee
    def test_02_valid_employee(self):
        self.add_user("employee1", "EMPLOYEE")
        result = self.conn.execute(
            "SELECT role FROM Users WHERE net_id = ?",
            ("employee1",)
        ).fetchone()
        self.assertEqual(result[0], "EMPLOYEE")

    # DB-03: Invalid role
    def test_03_invalid_role(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add_user("user1", "ADMIN")

    # DB-04: Duplicate user ID
    def test_04_duplicate_user(self):
        self.add_user()
        with self.assertRaises(sqlite3.IntegrityError):
            self.add_user()

    # DB-05: Missing required item name
    def test_05_missing_item_name(self):
        self.add_user("employee1", "EMPLOYEE")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Items "
                "(name, category, date_found, registered_by) "
                "VALUES (?, ?, ?, ?)",
                (None, "Personal", "2026-12-05", "employee1")
            )

    # DB-06: Valid lost item report
    def test_06_valid_report(self):
        self.add_user()
        self.conn.execute(
            "INSERT INTO Report "
            "(net_id, item_name, category, date_lost) "
            "VALUES (?, ?, ?, ?)",
            ("student1", "Wallet", "Personal", "2026-12-05")
        )
        result = self.conn.execute(
            "SELECT item_name FROM Report"
        ).fetchone()
        self.assertEqual(result[0], "Wallet")

    # DB-07: Default report status
    def test_07_default_report_status(self):
        self.add_user()
        self.conn.execute(
            "INSERT INTO Report "
            "(net_id, item_name, category, date_lost) "
            "VALUES (?, ?, ?, ?)",
            ("student1", "Phone", "Electronics", "2026-12-05")
        )
        result = self.conn.execute(
            "SELECT status FROM Report"
        ).fetchone()
        self.assertEqual(result[0], "OPEN")

    # DB-08: Duplicate claim
    def test_08_duplicate_claim(self):
        self.add_user()
        item_id = self.add_item()
        sql = "INSERT INTO Claim (item_id, net_id, status) VALUES (?, ?, ?)"
        values = (item_id, "student1", "PENDING")

        self.conn.execute(sql, values)

        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(sql, values)

    # DB-09: Claim for nonexistent item
    def test_09_invalid_claim_item(self):
        self.add_user()
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Claim (item_id, net_id, status) "
                "VALUES (?, ?, ?)",
                (999, "student1", "PENDING")
            )

    # DB-10: Report from nonexistent user
    def test_10_invalid_report_user(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO Report "
                "(net_id, item_name, category, date_lost) "
                "VALUES (?, ?, ?, ?)",
                ("unknown", "Wallet", "Personal", "2026-12-05")
            )


if __name__ == "__main__":
    unittest.main()

