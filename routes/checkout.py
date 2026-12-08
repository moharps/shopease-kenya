import re
import sqlite3

from flask import (
    Blueprint, abort, flash, redirect, render_template, request, session, url_for
)

from db import get_db
from routes.cart import build_cart, get_cart

checkout_bp = Blueprint("checkout", __name__)

PHONE_LOCAL = re.compile(r"^0[17]\d{8}$")        # 0712345678, 0112345678
PHONE_INTL = re.compile(r"^\+?254[17]\d{8}$")    # +254712345678, 254712345678


class OrderError(Exception):
    """Raised when an order cannot be completed. The message is shown to the customer."""


# ---------- validation ----------

def normalize_phone(raw):
    """Return the number as +254XXXXXXXXX, or None if it isn't a valid Kenyan mobile."""
    cleaned = re.sub(r"[\s\-().]", "", raw)
    if PHONE_LOCAL.match(cleaned):
        return "+254" + cleaned[1:]
    if PHONE_INTL.match(cleaned):
        return "+" + cleaned.lstrip("+")
    return None


def validate(form):
    """Return (values, normalized_phone, errors) for the submitted checkout form."""
    values = {
        "customer_name": " ".join(form.get("customer_name", "").split()),
        "phone": form.get("phone", "").strip(),
        "address": form.get("address", "").strip(),
        "notes": form.get("notes", "").strip(),
    }
    errors = {}

    name = values["customer_name"]
    if not 2 <= len(name) <= 100 or not any(ch.isalpha() for ch in name):
        errors["customer_name"] = "Please enter your full name."

    phone = normalize_phone(values["phone"])
    if phone is None:
        errors["phone"] = "Enter a valid Kenyan number, e.g. 0712 345 678 or +254 712 345 678."

    if not 10 <= len(values["address"]) <= 300:
        errors["address"] = ("Please give a full delivery address (10 to 300 characters): "
                             "building, street and area.")

    if len(values["notes"]) > 300:
        errors["notes"] = "Delivery notes can be at most 300 characters."

    return values, phone, errors


# ---------- saving the order ----------

def place_order(cart, values, phone):
    """Save the order in ONE transaction. Returns (order_id, error_message)."""
    db = get_db()
    ids = [int(key) for key in cart]
    placeholders = ",".join("?" * len(ids))   # only "?" characters, never user text

    try:
        # Lock the database for writing before we read stock.
        db.execute("BEGIN IMMEDIATE")

        rows = db.execute(
            f"SELECT id, name, price, stock FROM products WHERE id IN ({placeholders})",
            ids,
        ).fetchall()
        by_id = {row["id"]: row for row in rows}

        lines = []
        total = 0
        for key, qty in cart.items():
            product = by_id.get(int(key))
            if product is None:
                raise OrderError("An item in your cart is no longer available.")
            if qty > product["stock"]:
                raise OrderError(
                    f"Only {product['stock']} of {product['name']} left in stock. "
                    "Please update your cart."
                )
            lines.append((product, qty))
            total += product["price"] * qty      # price comes from the database

        cursor = db.execute(
            """
            INSERT INTO orders (customer_name, phone, address, notes, total, payment_method)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (values["customer_name"], phone, values["address"], values["notes"],
             total, "Cash on Delivery"),
        )
        order_id = cursor.lastrowid

        for product, qty in lines:
            db.execute(
                """
                INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, product["id"], product["name"], product["price"], qty),
            )
            updated = db.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                (qty, product["id"], qty),
            )
            if updated.rowcount != 1:
                raise OrderError(f"Sorry, {product['name']} just went out of stock.")

        db.commit()
        return order_id, None

    except OrderError as error:
        db.rollback()
        return None, str(error)
    except sqlite3.Error:
        db.rollback()
        return None, "Something went wrong while saving your order. Please try again."


# ---------- routes ----------

@checkout_bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, total = build_cart()

    if not items:
        flash("Your cart is empty.", "error")
        return redirect(url_for("cart.view_cart"))

    unavailable = [i for i in items if i["product"]["stock"] == 0 or i["over_stock"]]
    if unavailable:
        flash("Some items are no longer available in the quantity you chose. "
              "Please review your cart.", "warning")
        return redirect(url_for("cart.view_cart"))

    values = {"customer_name": "", "phone": "", "address": "", "notes": ""}
    errors = {}

    if request.method == "POST":
        values, phone, errors = validate(request.form)
        if not errors:
            order_id, error = place_order(get_cart(), values, phone)
            if order_id:
                session.pop("cart", None)
                session["last_order_id"] = order_id
                return redirect(url_for("checkout.confirmation", order_id=order_id))
            flash(error, "error")
            return redirect(url_for("cart.view_cart"))

    return render_template(
        "checkout/checkout.html",
        items=items, total=total, values=values, errors=errors,
    )


@checkout_bp.route("/order/<int:order_id>/confirmation")
def confirmation(order_id):
    # Only the browser that placed this order may see it.
    if session.get("last_order_id") != order_id:
        abort(404)

    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        abort(404)

    items = db.execute(
        """
        SELECT product_name, unit_price, quantity
        FROM order_items WHERE order_id = ? ORDER BY id
        """,
        (order_id,),
    ).fetchall()

    return render_template("checkout/confirmation.html", order=order, items=items)