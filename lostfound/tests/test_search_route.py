# Developed with AI assistance
# basic tests for the search page
import sqlite3
from pathlib import Path

import pytest

flask = pytest.importorskip("flask")

import app as app_module  # noqa: E402

LOSTFOUND = Path(__file__).resolve().parent.parent


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(db_path)
    conn.executescript((LOSTFOUND / "schema.sql").read_text(encoding="utf-8"))
    conn.execute("INSERT INTO Users VALUES ('emp1', 'x', 'Test Employee', 'EMPLOYEE')")
    conn.execute(
        "INSERT INTO Items (name, category, description, date_found, registered_by) "
        "VALUES ('Brown Wallet', 'Wallets', 'leather wallet', '2026-12-03', 'emp1')"
    )
    conn.execute(
        "INSERT INTO Items (name, category, description, date_found, registered_by) "
        "VALUES ('Blue Phone', 'Electronics', 'cracked screen', '2026-12-05', 'emp1')"
    )
    conn.commit()
    conn.close()

    # the real function always opens database.db, so tests swap it
    def fake_get_db_connection():
        c = sqlite3.connect(db_path)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        return c

    monkeypatch.setattr("routes.items.get_db_connection", fake_get_db_connection)
    app_module.app.config["TESTING"] = True
    app_module.app.config["SECRET_KEY"] = "test-only"
    return app_module.app.test_client()


def test_page_loads_at_items(client):
    response = client.get("/items")
    assert response.status_code == 200


def test_page_loads_at_slash(client):
    response = client.get("/")
    assert response.status_code == 200


def test_keyword_search(client):
    html = client.get("/items?keyword=wallet").get_data(as_text=True)
    assert "leather wallet" in html
    assert "cracked screen" not in html


def test_category_filter(client):
    html = client.get("/items?category=Electronics").get_data(as_text=True)
    assert "cracked screen" in html
    assert "leather wallet" not in html


def test_date_range(client):
    html = client.get("/items?date_from=2026-12-04&date_to=2026-12-05").get_data(as_text=True)
    assert "cracked screen" in html
    assert "leather wallet" not in html


def test_no_results(client):
    html = client.get("/items?keyword=laptop").get_data(as_text=True)
    assert "No matching items were found." in html


def test_bad_category(client):
    html = client.get("/items?category=Cars").get_data(as_text=True)
    assert "Pick a category from the list." in html


def test_bad_date(client):
    html = client.get("/items?date_from=12/05/2026").get_data(as_text=True)
    assert "Found from must be a date like 2026-12-05." in html
