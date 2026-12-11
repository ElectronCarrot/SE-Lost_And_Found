
# this is the search page for found items

from datetime import datetime

from flask import Blueprint, flash, render_template, request

from db import get_db_connection

items_bp = Blueprint("items", __name__)

# the categories we use in the dropdown
CATEGORIES = ["Clothes", "Bags", "Electronics", "Jewelry", "Wallets", "Miscellaneous"]


# Home / Item Search
@items_bp.route("/")
@items_bp.route("/items")
def items():
    # get what they typed in the form
    keyword = request.args.get("keyword", "").strip()
    category = request.args.get("category", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    # keep the form filled in after they hit search
    filters = {
        "keyword": keyword,
        "category": category,
        "date_from": date_from,
        "date_to": date_to,
    }

    error = None

    # make sure the category is one of ours
    if category != "":
        ok = False
        for name in CATEGORIES:
            if name.lower() == category.lower():
                category = name
                filters["category"] = name
                ok = True
        if ok == False:
            error = "Pick a category from the list."

    # make sure the dates are real dates like 2026-12-05
    if error is None and date_from != "":
        try:
            datetime.strptime(date_from, "%Y-%m-%d")
        except ValueError:
            error = "Found from must be a date like 2026-12-05."

    if error is None and date_to != "":
        try:
            datetime.strptime(date_to, "%Y-%m-%d")
        except ValueError:
            error = "Found to must be a date like 2026-12-05."

    # from can't be after to
    if error is None and date_from != "" and date_to != "":
        if date_from > date_to:
            error = "The from date has to be before the to date."

    found = []

    if error is not None:
        flash(error)
    else:
        # open the database the same way the team said to
        conn = get_db_connection()

        # start with items that have not been claimed yet
        sql = (
            "SELECT i.item_id AS id, i.name, i.category, i.description, "
            "i.date_found, i.image_path "
            "FROM Items i "
            "WHERE NOT EXISTS ("
            "SELECT 1 FROM Claim c "
            "WHERE c.item_id = i.item_id AND c.status = 'APPROVED')"
        )
        params = []

        # if they typed a keyword, look in the name and description
        if keyword != "":
            sql = sql + " AND (i.name LIKE ? OR i.description LIKE ?)"
            like = "%" + keyword + "%"
            params.append(like)
            params.append(like)

        # add the other filters if they picked them
        if category != "":
            sql = sql + " AND i.category = ?"
            params.append(category)

        if date_from != "":
            sql = sql + " AND i.date_found >= ?"
            params.append(date_from)

        if date_to != "":
            sql = sql + " AND i.date_found <= ?"
            params.append(date_to)

        sql = sql + " ORDER BY i.date_found DESC"

        # ? marks mean the typed text is just data, it can't change the sql
        found = conn.execute(sql, params).fetchall()
        conn.close()

    return render_template(
        "items.html",
        items=found,
        filters=filters,
        categories=CATEGORIES,
    )


@items_bp.route("/items/<int:item_id>")
def item_detail(item_id):
    conn = get_db_connection()

    try:
        item = conn.execute(
            """
            SELECT
                item_id,
                name,
                category,
                description,
                date_found,
                found_location,
                image_path
            FROM Items
            WHERE item_id = ?
            """,
            (item_id,)
        ).fetchone()
    finally:
        conn.close()

    if item is None:
        return "Item not found", 404

    return render_template("item_detail.html", item=item)
