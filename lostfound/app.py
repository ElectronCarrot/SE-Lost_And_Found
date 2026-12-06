# user interface layer: web pages, mock login, role checks
# run this to start site

from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

from routes.items import items_bp

app = Flask(__name__)
app.secret_key = "replace-this-with-a-secret-key"
app.register_blueprint(items_bp)  # search page in routes/items.py

# Database connection
def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    return render_template("login.html")


# Logout
@app.route("/logout")
def logout():
    return redirect(url_for("login"))


# Report Lost Item
@app.route("/report", methods=["GET", "POST"])
def report():
    return render_template("report_new.html")


# Register Found Item (Employees)
@app.route("/items/new", methods=["GET", "POST"])
def item_new():
    return render_template("item_new.html")


# View Item Details
@app.route("/items/<int:item_id>")
def item_detail(item_id):
    return render_template("item_detail.html")


# Review Claims (Employees)
@app.route("/claims")
def claims():
    return render_template("claims.html")


# Access Denied
@app.route("/denied")
def denied():
    return render_template("denied.html")


if __name__ == "__main__":
    app.run(debug=True)
