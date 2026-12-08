"""Create a fresh ShopEase Kenya demo database.

Usage:
    python setup_demo.py             tables, sample products and placeholder images
    python setup_demo.py --orders    ...plus 20 demo orders for the dashboard
    python setup_demo.py --yes       skip the confirmation question

WARNING: this deletes all existing data in instance/shopease.db.
"""
import subprocess
import sys

from app import app
from db import run_sql_file


def main():
    if "--yes" not in sys.argv:
        print("This will delete ALL existing data in instance/shopease.db.")
        if input("Type YES to continue: ").strip() != "YES":
            print("Cancelled. Nothing was changed.")
            return

    with app.app_context():
        run_sql_file("schema.sql")
        run_sql_file("seed.sql")
    print("Database created with sample products.")

    subprocess.run([sys.executable, "make_placeholders.py"], check=True)

    if "--orders" in sys.argv:
        subprocess.run([sys.executable, "seed_orders.py"], check=True)

    print()
    print("Next step: create your admin account with")
    print("    flask --app app create-admin")


if __name__ == "__main__":
    main()