# Seed file: inserts sample data into the database

from db import get_db_connection
from werkzeug.security import generate_password_hash


def seed_database():
    conn = get_db_connection()

    # Sample users
    users = [
        ("AMM123456", generate_password_hash("password123"), "Alex Morgan", "STUDENT"),
        ("JWW234567", generate_password_hash("password123"), "Jamie Wilson", "STUDENT"),
        ("TBR345678", generate_password_hash("password123"), "Taylor Brooks", "STUDENT"),
        ("JSS456789", generate_password_hash("password123"), "Jordan Smith", "EMPLOYEE"),
        ("CAD567890", generate_password_hash("password123"), "Casey Davis", "EMPLOYEE")
    ]

    conn.executemany("""
        INSERT OR IGNORE INTO Users (net_id, password, name, role)
        VALUES (?, ?, ?, ?)
    """, users)

    
    # Sample found items, NOTE: manually assigning item ids here so that our seeded claims are accurate, this is for the sake of demoing the project with some premade data
    items = [
        (1, "Black Backpack", "Bags",
         "Black backpack with a laptop compartment",
         "2026-11-20", None, "JSS456789"),

        (2, "Water Bottle", "Miscellaneous",
         "Blue stainless steel water bottle",
         "2026-11-22", None, "CAD567890"),

        (3, "Calculator", "Electronics",
         "TI-84 graphing calculator",
         "2026-11-25", None, "JSS456789"),

        (4, "Student ID Holder", "Miscellaneous",
         "Clear plastic ID holder with a lanyard",
         "2026-11-28", None, "CAD567890")
    ]

    conn.executemany("""
        INSERT OR IGNORE INTO Items
        (item_id, name, category, description, date_found, image_path, registered_by)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, items)

    
    # Sample lost-item reports
    reports = [
        ("AMM123456", "Laptop Charger", "Electronics",
         "Black Dell laptop charger", "2026-11-19", "OPEN"),

        ("JWW234567", "Notebook", "Miscellaneous",
         "Blue notebook with handwritten notes", "2026-11-23", "OPEN"),

        ("TBR345678", "AirPods Case", "Electronics",
         "White wireless earbuds charging case", "2026-11-26", "OPEN")
    ]

    for report in reports:
        conn.execute("""
            INSERT INTO Report
            (net_id, item_name, category, description, date_lost, status)
            SELECT ?, ?, ?, ?, ?, ?
            WHERE NOT EXISTS (
                SELECT 1 FROM Report
                WHERE net_id = ?
                AND item_name = ?
                AND category = ?
                AND description = ?
                AND date_lost = ?
                AND status = ?
            )
        """, report + report)

    # Sample claims
    claims = [
        (1, "AMM123456", "PENDING"),
        (3, "TBR345678", "PENDING")
    ]

    conn.executemany("""
        INSERT OR IGNORE INTO Claim (item_id, net_id, status)
        VALUES (?, ?, ?)
    """, claims)


    conn.commit()
    conn.close()


if __name__ == "__main__":
    seed_database()
    print("Database seeded successfully!")
