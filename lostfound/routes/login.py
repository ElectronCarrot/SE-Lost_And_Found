
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db_connection

login_bp = Blueprint("auth", __name__)

@login_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        net_id = request.form["netId"].strip()
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM Users WHERE net_id = ? AND password = ?",
            (net_id, password)
        ).fetchone()
        conn.close()

        if user is None:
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
