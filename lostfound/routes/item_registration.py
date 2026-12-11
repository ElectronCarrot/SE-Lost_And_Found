from contextlib import closing
from datetime import date
from secrets import compare_digest, token_urlsafe

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

if __package__ == "lostfound.routes":
    from .. import db
else:
    import db


item_registration_bp = Blueprint("item_registration", __name__)


CSRF_KEY = "item_registration_csrf"
FIELDS = ("name", "category", "description", "found_location", "found_date")

CATEGORIES = [
    "Clothes",
    "Bags",
    "Electronics",
    "Jewelry",
    "Wallets",
    "Miscellaneous",
]


@item_registration_bp.route("/items/new", methods=["GET", "POST"])
def item_new():
    net_id = session.get("net_id")
    if not net_id:
        return redirect(url_for("auth.login"))

    with closing(db.get_db_connection()) as connection:
        user = connection.execute(
            "SELECT net_id, name, role FROM Users WHERE net_id = ?", (net_id,)
        ).fetchone()
        if user is None:
            session.clear()
            return redirect(url_for("auth.login"))
        if user["role"] != "EMPLOYEE":
            return render_template("denied.html"), 403

        if request.method != "POST":
            if CSRF_KEY not in session:
                session[CSRF_KEY] = token_urlsafe()
            return render_template(
                "item_new.html",
                user=user,
                csrf_token=session[CSRF_KEY],
                categories=CATEGORIES,
            )
            
        token = session.get(CSRF_KEY)
        submitted_token = request.form.get("csrf_token", "")
        if not token or not compare_digest(token.encode(), submitted_token.encode()):
            abort(400, "Reload the registration form and try again.")

        values = {field: request.form.get(field, "").strip() for field in FIELDS}
        error = validate(values)
        if error:
            flash(error)
            return render_template(
                "item_new.html", user=user, values=values, csrf_token=token, categories=CATEGORIES
            ), 400

        with connection:
            connection.execute(
                "INSERT INTO Items "
                "(name, category, description, found_location, date_found, registered_by) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (*[values[field] for field in FIELDS], user["net_id"]),
            )

    flash("Found item registered.")
    return redirect(url_for(".item_new"))


def validate(values):
    required_fields = ("name", "category", "description", "found_date")
    
    if not all(values[field] for field in required_fields):
        return "Complete required fields before registering the item."

    found_date = values["found_date"]
    try:
        parsed_date = date.fromisoformat(found_date)
    except ValueError:
        return "Enter a valid date found."
    if parsed_date.isoformat() != found_date:
        return "Enter a valid date found."
    return None
