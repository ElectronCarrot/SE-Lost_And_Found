# Lost item report processing
# Author: Muneer Bradost

from datetime import date
from secrets import compare_digest, token_urlsafe
from flask import Blueprint, render_template, request, session, redirect, flash, url_for
import sqlite3

reports_bp = Blueprint("reports", __name__)
CSRF_SESSION_KEY = "report_csrf_token"

CATEGORIES = [
    "Clothes",
    "Bags",
    "Electronics",
    "Jewelry",
    "Wallets",
    "Miscellaneous",
]


def create_report(conn, net_id, item_name, category,
                  description, date_lost):

    # Validate required fields
    if not net_id or not net_id.strip():
        raise ValueError("User login is required.")

    if not item_name or not item_name.strip():
        raise ValueError("Item name is required.")
      
    if not category or not category.strip():
        raise ValueError("Category is required.")

    if category.strip() not in CATEGORIES:
        raise ValueError("Select a valid category.")

    if not date_lost:
        raise ValueError("Date lost is required.")

    # Validate the date
    try:
        lost_date = date.fromisoformat(date_lost)
        if lost_date.isoformat() != date_lost:
            raise ValueError
    except ValueError:
        raise ValueError("Invalid date format.")

    if lost_date > date.today():
        raise ValueError("Date lost cannot be in the future.")

    # Save the report to the database
    try:
        cursor = conn.execute(
            """
            INSERT INTO Report
            (net_id, item_name, category, description, date_lost)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                net_id.strip(),
                item_name.strip(),
                category.strip(),
                (description or "").strip(),
                lost_date.isoformat()
            )
        )

        conn.commit()
        return cursor.lastrowid

    except Exception:
        conn.rollback()
        raise


@reports_bp.route("/report-lost-item", methods=["GET", "POST"])
def report_lost_item():
    net_id = session.get("net_id")

    if not net_id:
        return redirect(url_for("auth.login"))

    if request.method == "GET":
        session[CSRF_SESSION_KEY] = token_urlsafe(32)
        return render_template(
            "report_new.html",
            csrf_token=session[CSRF_SESSION_KEY],
            categories=CATEGORIES
        )

    submitted_token = request.form.get("csrf_token", "")
    session_token = session.get(CSRF_SESSION_KEY, "")

    if not submitted_token or not session_token or not compare_digest(
        submitted_token, session_token
    ):
        flash("Invalid form submission. Please try again.")
        return render_template(
            "report_new.html",
            csrf_token=session_token,
            categories=CATEGORIES
        ), 400

    from db import get_db_connection

    conn = get_db_connection()

    try:
        create_report(
            conn,
            net_id,
            request.form.get("name"),
            request.form.get("category"),
            request.form.get("description"),
            request.form.get("date_lost")
        )

        flash("Lost item report submitted successfully.")
        return redirect(url_for("reports.report_lost_item"))

    except ValueError as error:
        flash(str(error))
        return render_template(
            "report_new.html",
            csrf_token=session_token,
            categories=CATEGORIES
        ), 400

    except sqlite3.Error:
        flash("Unable to save the report.")
        return render_template(
            "report_new.html",
            csrf_token=session_token,
            categories=CATEGORIES
        ), 500

    finally:
        conn.close()
