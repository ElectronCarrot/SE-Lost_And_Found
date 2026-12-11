from functools import wraps

from flask import Blueprint, flash, redirect, render_template, session, url_for

from db import get_db_connection


claims_bp = Blueprint("claims", __name__)


def employee_required(view):
    """Allow only signed-in employees to access a claim route."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("role") != "EMPLOYEE":
            flash("Employee access is required.")
            return render_template("denied.html"), 403
        return view(*args, **kwargs)

    return wrapped_view


def get_pending_claims():
    """Return pending claims with the item and claimant names."""
    conn = get_db_connection()
    try:
        return conn.execute(
            """
            SELECT
                Claim.item_id,
                Claim.net_id,
                Items.name AS item_name,
                Users.name AS claimant_name,
                '' AS submitted_at,
                Claim.status
            FROM Claim
            JOIN Items ON Items.item_id = Claim.item_id
            JOIN Users ON Users.net_id = Claim.net_id
            WHERE Claim.status = ?
            ORDER BY Items.name, Users.name
            """,
            ("PENDING",),
        ).fetchall()
    finally:
        conn.close()


@claims_bp.route("/claims")
@employee_required
def review_claims():
    """Display all claims that are waiting for employee review."""
    return render_template("claims.html", claims=get_pending_claims())


@claims_bp.route("/claims/<int:item_id>", methods=["POST"])
def submit_claim(item_id):
    """Allow a student to submit or resubmit a claim for an item."""

    # Make sure the user is logged in as a student.
    if session.get("role") != "STUDENT":
        flash("You must be logged in as a student to submit a claim.")
        return redirect(url_for("auth.login"))

    net_id = session["net_id"]

    conn = get_db_connection()

    try:
        # Check that the item exists.
        item = conn.execute(
            "SELECT item_id FROM Items WHERE item_id = ?",
            (item_id,)
        ).fetchone()

        if item is None:
            flash("Item not found.")
            return redirect(url_for("items.items"))

        # Check whether someone has already had a claim approved.
        approved = conn.execute(
            """
            SELECT 1 FROM Claim
            WHERE item_id = ? AND status = 'APPROVED'
            """,
            (item_id,)
        ).fetchone()

        if approved:
            flash("This item has already been claimed.")
            return redirect(url_for("items.item_detail", item_id=item_id))

        # Check whether this student has already submitted a claim.
        existing = conn.execute(
            """
            SELECT status FROM Claim
            WHERE item_id = ? AND net_id = ?
            """,
            (item_id, net_id)
        ).fetchone()

        if existing is None:
            # First claim for this student and item.
            conn.execute(
                """
                INSERT INTO Claim (item_id, net_id, status)
                VALUES (?, ?, 'PENDING')
                """,
                (item_id, net_id)
            )
            flash("Your claim has been submitted for review.")

        elif existing["status"] == "DENIED":
            # Allow the student to try again.
            conn.execute(
                """
                UPDATE Claim
                SET status = 'PENDING'
                WHERE item_id = ? AND net_id = ?
                """,
                (item_id, net_id)
            )
            flash("Your claim has been resubmitted for review.")

        else:
            flash("You already have a claim for this item.")

        conn.commit()

    finally:
        conn.close()

    return redirect(url_for("items.item_detail", item_id=item_id))


def _update_claim_status(item_id, net_id, status):
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            """
            UPDATE Claim
            SET status = ?
            WHERE item_id = ? AND net_id = ? AND status = ?
            """,
            (status, item_id, net_id, "PENDING"),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


@claims_bp.route("/claims/<int:item_id>/<net_id>/approve", methods=["POST"])
@employee_required
def approve_claim(item_id, net_id):
    """Approve a pending claim."""
    updated = _update_claim_status(item_id, net_id, "APPROVED")
    flash("Claim approved." if updated else "Pending claim not found.")
    return redirect(url_for("claims.review_claims"))


@claims_bp.route("/claims/<int:item_id>/<net_id>/deny", methods=["POST"])
@employee_required
def deny_claim(item_id, net_id):
    """Deny a pending claim."""
    updated = _update_claim_status(item_id, net_id, "DENIED")
    flash("Claim denied." if updated else "Pending claim not found.")
    return redirect(url_for("claims.review_claims"))
