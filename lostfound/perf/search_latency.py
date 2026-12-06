# Developed with AI assistance
# quick speed check for search (QR-01: 95% of searches under 2 seconds)
# run from the lostfound folder:  python perf/search_latency.py
import random
import sqlite3
import statistics
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent
CATEGORIES = ["Clothes", "Bags", "Electronics", "Jewelry", "Wallets", "Miscellaneous"]
WORDS = ["black", "blue", "wallet", "phone", "hoodie", "keys", "laptop", "ring"]

random.seed(3354)
conn = sqlite3.connect(":memory:")
conn.executescript((FOLDER / "schema.sql").read_text(encoding="utf-8"))
conn.execute("INSERT INTO Users VALUES ('emp1', 'x', 'Fake Employee', 'EMPLOYEE')")

# make 8000 fake items
n = 0
while n < 8000:
    name = "item " + str(n)
    category = random.choice(CATEGORIES)
    description = random.choice(WORDS) + " " + random.choice(WORDS)
    date_found = "2026-11-" + str(random.randint(1, 30)).zfill(2)
    conn.execute(
        "INSERT INTO Items (name, category, description, date_found, registered_by) "
        "VALUES (?, ?, ?, ?, 'emp1')",
        (name, category, description, date_found),
    )
    n = n + 1

# same kind of keyword search as items.py
sql = (
    "SELECT i.item_id AS id, i.name, i.category, i.description, "
    "i.date_found, i.image_path "
    "FROM Items i "
    "WHERE NOT EXISTS ("
    "SELECT 1 FROM Claim c "
    "WHERE c.item_id = i.item_id AND c.status = 'APPROVED') "
    "AND (i.name LIKE ? OR i.description LIKE ?)"
)

# a few warm up searches, not timed
i = 0
while i < 20:
    like = "%" + random.choice(WORDS) + "%"
    conn.execute(sql, (like, like)).fetchall()
    i = i + 1

times = []
i = 0
while i < 200:
    like = "%" + random.choice(WORDS) + "%"
    start = time.perf_counter()
    conn.execute(sql, (like, like)).fetchall()
    times.append((time.perf_counter() - start) * 1000)
    i = i + 1

times.sort()
p95 = times[189]  # 190th out of 200
print("records: 8000, timed searches: 200")
print("p95:", round(p95, 3), "ms")
print("QR-01 met:", "YES" if p95 < 2000 else "NO")
