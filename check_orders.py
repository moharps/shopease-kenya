import sqlite3

conn = sqlite3.connect("instance/shopease.db")
conn.row_factory = sqlite3.Row

print("ORDERS")
for o in conn.execute(
    "SELECT id, customer_name, phone, total, status, payment_method, created_at "
    "FROM orders ORDER BY id"
):
    print(" ", dict(o))

print("\nORDER ITEMS")
for i in conn.execute(
    "SELECT order_id, product_id, product_name, unit_price, quantity "
    "FROM order_items ORDER BY id"
):
    print(" ", dict(i))

print("\nCURRENT STOCK (products 1 and 2)")
for p in conn.execute("SELECT id, name, stock FROM products WHERE id IN (1, 2)"):
    print(" ", dict(p))

conn.close()