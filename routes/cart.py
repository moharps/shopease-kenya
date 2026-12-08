from flask import (
    Blueprint, abort, flash, redirect, render_template, request, session, url_for
)

from db import get_db

cart_bp = Blueprint("cart", __name__, url_prefix="/cart")

MAX_PER_ITEM = 99


# ---------- helpers ----------

def get_cart():
    """Return the cart as a dict {"product_id": quantity}."""
    cart = session.get("cart", {})
    return dict(cart) if isinstance(cart, dict) else {}


def cart_count():
    """Total number of units in the cart (shown in the navbar)."""
    return sum(q for q in get_cart().values() if isinstance(q, int))


def parse_quantity(value):
    """Return an int from 1 to MAX_PER_ITEM, or None if the value is invalid."""
    try:
        qty = int(value)
    except (TypeError, ValueError):
        return None
    return qty if 1 <= qty <= MAX_PER_ITEM else None


def safe_next():
    """Where to go after an action. Only same-site paths are accepted."""
    target = request.form.get("next", "")
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("shop.products")


def fetch_product(product_id):
    return get_db().execute(
        "SELECT id, name, price, stock, image FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()


def build_cart():
    """Load the cart products from the database. Returns (items, total)."""
    cart = get_cart()
    if not cart:
        return [], 0

    ids = [int(key) for key in cart]
    # We only generate "?" characters here, never user text, so this is safe.
    placeholders = ",".join("?" * len(ids))
    rows = get_db().execute(
        f"SELECT id, name, price, stock, image FROM products WHERE id IN ({placeholders})",
        ids,
    ).fetchall()
    by_id = {row["id"]: row for row in rows}

    items = []
    cleaned = {}
    total = 0
    for key, qty in cart.items():
        product = by_id.get(int(key))
        if product is None:          # product was deleted after being added
            continue
        cleaned[key] = qty
        subtotal = product["price"] * qty
        total += subtotal
        items.append({
            "product": product,
            "quantity": qty,
            "subtotal": subtotal,
            "over_stock": qty > product["stock"],
            "max_qty": max(1, min(product["stock"], MAX_PER_ITEM)),
        })

    if cleaned != cart:
        session["cart"] = cleaned
    return items, total


# ---------- routes ----------

@cart_bp.route("/")
def view_cart():
    items, total = build_cart()
    return render_template("cart/cart.html", items=items, total=total)


@cart_bp.route("/add/<int:product_id>", methods=["POST"])
def add(product_id):
    product = fetch_product(product_id)
    if product is None:
        abort(404)

    qty = parse_quantity(request.form.get("quantity", 1))
    if qty is None:
        flash(f"Please choose a quantity between 1 and {MAX_PER_ITEM}.", "error")
        return redirect(safe_next())

    if product["stock"] == 0:
        flash(f"Sorry, {product['name']} is out of stock.", "error")
        return redirect(safe_next())

    cart = get_cart()
    key = str(product_id)
    new_qty = cart.get(key, 0) + qty

    if new_qty > product["stock"]:
        new_qty = product["stock"]
        flash(f"Only {product['stock']} of {product['name']} in stock. "
              f"Your cart has been set to {new_qty}.", "warning")
    else:
        flash(f"Added {product['name']} to your cart.", "success")

    cart[key] = new_qty
    session["cart"] = cart
    return redirect(safe_next())


@cart_bp.route("/update/<int:product_id>", methods=["POST"])
def update(product_id):
    cart = get_cart()
    key = str(product_id)
    if key not in cart:
        return redirect(url_for("cart.view_cart"))

    product = fetch_product(product_id)
    if product is None or product["stock"] == 0:
        cart.pop(key, None)
        session["cart"] = cart
        flash("That item is no longer available and was removed.", "error")
        return redirect(url_for("cart.view_cart"))

    qty = parse_quantity(request.form.get("quantity"))
    if qty is None:
        flash(f"Please enter a quantity between 1 and {MAX_PER_ITEM}.", "error")
        return redirect(url_for("cart.view_cart"))

    if qty > product["stock"]:
        qty = product["stock"]
        flash(f"Only {product['stock']} of {product['name']} available. "
              "Quantity adjusted.", "warning")
    else:
        flash("Cart updated.", "success")

    cart[key] = qty
    session["cart"] = cart
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/remove/<int:product_id>", methods=["POST"])
def remove(product_id):
    cart = get_cart()
    if cart.pop(str(product_id), None) is not None:
        session["cart"] = cart
        flash("Item removed from your cart.", "success")
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/clear", methods=["POST"])
def clear():
    session.pop("cart", None)
    flash("Your cart has been cleared.", "success")
    return redirect(url_for("cart.view_cart"))