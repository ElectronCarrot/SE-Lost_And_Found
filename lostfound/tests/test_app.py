import re
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from flask import Blueprint, Flask

from lostfound.routes.item_registration import item_registration_bp


class TestItemRegistration(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "test.db"
        schema = Path(__file__).resolve().parents[1] / "schema.sql"
        with closing(self.connect()) as db, db:
            db.executescript(schema.read_text(encoding="utf-8"))
            db.executemany(
                "INSERT INTO Users (net_id, password, name, role) VALUES (?, ?, ?, ?)",
                [("staff1", "demo", "Staff", "EMPLOYEE"),
                 ("student1", "demo", "Student", "STUDENT")],
            )
        connection = patch(
            "lostfound.routes.item_registration.db.get_db_connection",
            side_effect=self.connect,
            create=True,
        )
        connection.start()
        self.addCleanup(connection.stop)
        templates = Path(__file__).resolve().parents[1] / "templates"
        app = Flask(__name__, template_folder=str(templates))
        app.config.update(TESTING=True, SECRET_KEY="test")
        auth = Blueprint("auth", __name__)
        auth.add_url_rule("/login", "login", lambda: "Login")
        app.register_blueprint(auth)
        app.register_blueprint(item_registration_bp)
        self.client = app.test_client()

    def connect(self):
        db = sqlite3.connect(self.database)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def sign_in(self, net_id):
        with self.client.session_transaction() as session:
            session["net_id"] = net_id

    def form(self, **changes):
        response = self.client.get("/items/new")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Register found item", response.data)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(token)
        return {
            "name": " Wallet ",
            "category": "Personal",
            "description": "Black leather",
            "found_location": "Library",
            "found_date": "2026-12-05",
            "csrf_token": token.group(1).decode(),
            **changes,
        }

    def test_employee_registers_item(self):
        self.sign_in("staff1")
        response = self.client.post("/items/new", data=self.form(registered_by="student1"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/items/new")
        self.assertIn(b"Found item registered.", self.client.get(response.location).data)
        with closing(self.connect()) as db, db:
            item = db.execute(
                "SELECT name, category, description, found_location, date_found, registered_by "
                "FROM Items"
            ).fetchone()
        self.assertEqual(tuple(item), ("Wallet", "Personal", "Black leather", "Library",
                                      "2026-12-05", "staff1"))

    def test_guest_and_student_cannot_register(self):
        for method in (self.client.get, self.client.post):
            with self.subTest(method=method.__name__):
                self.assertEqual(method("/items/new").location, "/login")
        self.sign_in("student1")
        for method in (self.client.get, self.client.post):
            with self.subTest(method=method.__name__):
                self.assertEqual(method("/items/new").status_code, 403)

    def test_invalid_date_preserves_form_and_does_not_insert(self):
        self.sign_in("staff1")
        response = self.client.post("/items/new", data=self.form(found_date="2026-02-30"))
        self.assertEqual(response.status_code, 400)
        self.assertIn(b'value="Library"', response.data)
        self.assertIn(b"Enter a valid date", response.data)
        with closing(self.connect()) as db, db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM Items").fetchone()[0], 0)

    def test_submission_requires_csrf_token(self):
        self.sign_in("staff1")
        response = self.client.post("/items/new", data=self.form(csrf_token="wrong"))
        self.assertEqual(response.status_code, 400)
        with closing(self.connect()) as db, db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM Items").fetchone()[0], 0)
