
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db_connection
from werkzeug.security import check_password_hash

login_bp = Blueprint("auth", __name__)

@login_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        net_id = request.form["netId"].strip()
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM Users WHERE net_id = ?",
            (net_id,)
        ).fetchone()
        conn.close()

        if user is None or not check_password_hash(user["password"], password):
            flash("Invalid NetId or password.")
            return render_template("login.html")
            
        session.clear()
        session["net_id"] = user["net_id"]
        session["name"] = user["name"]
        session["role"] = user["role"]
        return redirect(url_for("items.items"))

    return render_template("login.html")

@login_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
