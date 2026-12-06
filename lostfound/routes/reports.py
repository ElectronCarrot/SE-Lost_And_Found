# Lost item report processing
# Author: Muneer Bradost

from datetime import date


def create_report(conn, net_id, item_name, category,
                  description, date_lost):

    # Validate required fields
    if not net_id or not net_id.strip():
        raise ValueError("User login is required.")

    if not item_name or not item_name.strip():
        raise ValueError("Item name is required.")

    if not category or not category.strip():
        raise ValueError("Category is required.")

    if not date_lost:
        raise ValueError("Date lost is required.")

    # Validate the date
    try:
        lost_date = date.fromisoformat(date_lost)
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
