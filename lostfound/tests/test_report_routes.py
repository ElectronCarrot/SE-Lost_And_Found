
# P3 - Section 4: Testing and Quality Evidence
# Muneer Bradost - Team 5
# Lost item report HTTP integration tests
# Developed with AI assistance

import sqlite3
import sys
import tempfile
import unittest

from pathlib import Path
from datetime import date, timedelta
from types import ModuleType
from unittest.mock import patch
from flask import Flask, Blueprint

from lostfound.routes.reports import reports_bp
from lostfound.routes.items import items_bp


class TestReportRoutes(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db_path = Path(folder.name) / "test.db"

        root = Path(__file__).resolve().parent.parent

        conn = self.get_db_connection()
        conn.executescript(
            (root / "schema.sql").read_text(encoding="utf-8")
        )

        conn.execute(
            "INSERT INTO Users (net_id, password, name, role) "
            "VALUES (?, ?, ?, ?)",
            ("student1", "test123", "Test Student", "STUDENT")
        )

        conn.commit()
        conn.close()

        mock_db = ModuleType("db")
        mock_db.get_db_connection = self.get_db_connection

        db_patch = patch.dict(sys.modules, {"db": mock_db})
        db_patch.start()
        self.addCleanup(db_patch.stop)

        self.app = Flask(
            __name__,
            template_folder=str(root / "templates")
        )

        self.app.secret_key = "test-secret-key"
        self.app.testing = True
        self.app.register_blueprint(reports_bp)
        self.app.register_blueprint(items_bp)

        # Register a substitute login endpoint for isolated testing.
        auth_bp = Blueprint("auth", __name__)

        @auth_bp.route("/login")
        def login():
            return "Test login page"

        @auth_bp.route("/logout")
        def logout():
            return "Test logout page"

        self.app.register_blueprint(auth_bp)

        self.client = self.app.test_client()

        self.valid_data = {
            "name": "Laptop",
            "category": "Electronics",
            "description": "Black laptop",
            "date_lost": date.today().isoformat()
        }

    def get_db_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def login(self):
        with self.client.session_transaction() as session:
            session["net_id"] = "student1"
            session["role"] = "STUDENT"

        # Obtain a valid CSRF token from the report route.
        response = self.client.get("/report-lost-item")
        self.assertEqual(response.status_code, 200)

        with self.client.session_transaction() as session:
            self.valid_data["csrf_token"] = session[
                "report_csrf_token"
            ]

    def report_count(self):
        conn = self.get_db_connection()
        try:
            return conn.execute(
                "SELECT COUNT(*) FROM Report"
            ).fetchone()[0]
        finally:
            conn.close()

    def check_invalid(self, field, value, message):
        self.login()

        data = self.valid_data.copy()
        data[field] = value

        response = self.client.post(
            "/report-lost-item", data=data
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(message.encode(), response.data)
        self.assertEqual(self.report_count(), 0)

    def test_01_unauthorized_get(self):
        response = self.client.get("/report-lost-item")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")

    def test_02_unauthorized_post(self):
        response = self.client.post(
            "/report-lost-item", data=self.valid_data
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/login")
        self.assertEqual(self.report_count(), 0)

    def test_03_authenticated_get(self):
        self.login()

        response = self.client.get("/report-lost-item")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Report a Lost Item", response.data)
        self.assertIn(b"Submit Report", response.data)

        with self.client.session_transaction() as session:
            self.assertTrue(session.get("report_csrf_token"))

    def test_04_valid_submission(self):
        self.login()

        response = self.client.post(
            "/report-lost-item", data=self.valid_data
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.location, "/report-lost-item"
        )

        conn = self.get_db_connection()

        try:
            row = conn.execute(
                "SELECT net_id, item_name, category, "
                "description, date_lost, status FROM Report"
            ).fetchone()
        finally:
            conn.close()

        self.assertEqual(
            row,
            (
                "student1", "Laptop", "Electronics",
                "Black laptop",
                self.valid_data["date_lost"], "OPEN"
            )
        )

        self.assertEqual(self.report_count(), 1)

        with self.client.session_transaction() as session:
            messages = [
                message for category, message
                in session.get("_flashes", [])
            ]
            self.assertIn(
                "Lost item report submitted successfully.",
                messages
            )

    def test_05_empty_item_name(self):
        self.check_invalid(
            "name", "", "Item name is required."
        )

    def test_06_missing_category(self):
        self.check_invalid(
            "category", "", "Category is required."
        )

    def test_07_missing_date(self):
        self.check_invalid(
            "date_lost", "", "Date lost is required."
        )

    def test_08_invalid_date(self):
        self.check_invalid(
            "date_lost", "2026-02-30",
            "Invalid date format."
        )

    def test_09_future_date(self):
        tomorrow = (
            date.today() + timedelta(days=1)
        ).isoformat()

        self.check_invalid(
            "date_lost", tomorrow,
            "Date lost cannot be in the future."
        )

    def test_10_database_failure(self):
        self.login()

        with patch(
            "lostfound.routes.reports.create_report",
            side_effect=sqlite3.OperationalError(
                "Simulated database failure"
            )
        ):
            response = self.client.post(
                "/report-lost-item",
                data=self.valid_data
            )

        self.assertEqual(response.status_code, 500)
        self.assertIn(
            b"Unable to save the report.",
            response.data
        )
        self.assertEqual(self.report_count(), 0)

    def test_11_missing_csrf_token(self):
        self.login()

        data = self.valid_data.copy()
        data.pop("csrf_token")

        response = self.client.post(
            "/report-lost-item", data=data
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            b"Invalid form submission. Please try again.",
            response.data
        )
        self.assertEqual(self.report_count(), 0)

    def test_12_incorrect_csrf_token(self):
        self.login()

        data = self.valid_data.copy()
        data["csrf_token"] = "incorrect-token"

        response = self.client.post(
            "/report-lost-item", data=data
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            b"Invalid form submission. Please try again.",
            response.data
        )
        self.assertEqual(self.report_count(), 0)

    def test_13_missing_session_csrf_token(self):
        self.login()

        with self.client.session_transaction() as session:
            session.pop("report_csrf_token", None)

        response = self.client.post(
            "/report-lost-item", data=self.valid_data
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            b"Invalid form submission. Please try again.",
            response.data
        )
        self.assertEqual(self.report_count(), 0)

    def test_14_nonstandard_date_format(self):
        self.check_invalid(
            "date_lost", "20260101",
            "Invalid date format."
        )


if __name__ == "__main__":
    unittest.main()
