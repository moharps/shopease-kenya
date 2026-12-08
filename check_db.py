import sqlite3

conn = sqlite3.connect("instance/shopease.db")
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA foreign_keys = ON")

tables = [r["name"] for r in conn.execute(
    "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
print("Tables:", ", ".join(tables))

count = conn.execute("SELECT COUNT(*) AS n FROM products").fetchone()["n"]
print(f"\nProducts in database: {count}\n")

query = """
    SELECT p.id, p.name, p.price, p.stock, c.name AS category
    FROM products p
    JOIN categories c ON c.id = p.category_id
    ORDER BY p.id
"""
for row in conn.execute(query):
    print(f"{row['id']:>2} | {row['name']:<30} | KSh {row['price']:>5,} | "
          f"stock {row['stock']:>3} | {row['category']}")

print("\nTesting constraints (both inserts should be rejected):")
tests = [
    ("negative price",
     "INSERT INTO products (name, price, stock, category_id) VALUES (?, ?, ?, ?)",
     ("Bad product", -5, 1, 1)),
    ("non-existent category",
     "INSERT INTO products (name, price, stock, category_id) VALUES (?, ?, ?, ?)",
     ("Bad product", 100, 1, 999)),
]
for label, sql, params in tests:
    try:
        conn.execute(sql, params)
        conn.commit()
        print(f"  {label}: ACCEPTED (this is wrong!)")
    except sqlite3.IntegrityError as error:
        conn.rollback()
        print(f"  {label}: rejected -> {error}")

conn.close()