import random
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

DB_PATH = "instance/shopease.db"
MARKER = "Demo order"

FIRST = ["Wanjiku", "Otieno", "Achieng", "Kamau", "Mwangi", "Njeri", "Odhiambo",
         "Wambui", "Kiptoo", "Chebet", "Hassan", "Amina", "Mutua", "Akinyi"]
LAST = ["Kamau", "Otieno", "Mwangi", "Wafula", "Njoroge", "Abdi", "Kariuki",
        "Ochieng", "Mutiso", "Barasa"]
AREAS = ["Kilimani", "Westlands", "South B", "Embakasi", "Kasarani", "Lavington",
         "Rongai", "Kahawa West", "Ngong Road", "Parklands"]
STATUSES = ["Pending"] * 3 + ["Confirmed"] * 2 + ["Out for delivery"] * 2 \
           + ["Delivered"] * 10 + ["Cancelled"] * 2


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def clear():
    conn = connect()
    cursor = conn.execute("DELETE FROM orders WHERE notes = ?", (MARKER,))
    conn.commit()
    print(f"Removed {cursor.rowcount} demo orders.")


def seed(count=20):
    random.seed(42)
    conn = connect()
    products = conn.execute("SELECT id, name, price FROM products").fetchall()
    if not products:
        print("No products found. Run seed-db first.")
        return

    now = datetime.now(timezone.utc)
    moments = sorted(
        now - timedelta(days=random.randint(0, 9),
                        hours=random.randint(0, 23),
                        minutes=random.randint(0, 59))
        for _ in range(count)
    )

    for moment in moments:
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        phone = f"+2547{random.randint(0, 99999999):08d}"
        address = (f"House {random.randint(1, 60)}, {random.choice(AREAS)} Road, "
                   f"{random.choice(AREAS)}, Nairobi")
        lines = random.sample(products, random.randint(1, 3))
        quantities = [random.randint(1, 3) for _ in lines]
        total = sum(p["price"] * q for p, q in zip(lines, quantities))

        cursor = conn.execute(
            """
            INSERT INTO orders (customer_name, phone, address, notes, total,
                                payment_method, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'Cash on Delivery', ?, ?)
            """,
            (name, phone, address, MARKER, total,
             random.choice(STATUSES), moment.strftime("%Y-%m-%d %H:%M:%S")),
        )
        for product, qty in zip(lines, quantities):
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cursor.lastrowid, product["id"], product["name"], product["price"], qty),
            )

    conn.commit()
    print(f"Added {count} demo orders (stock levels were not changed).")


if __name__ == "__main__":
    if "--clear" in sys.argv:
        clear()
    else:
        seed()