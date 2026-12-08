import os
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import (
    Blueprint, abort, current_app, flash, g, redirect, render_template,
    request, session, url_for
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

# Hashing a dummy password when the username doesn't exist keeps the response
# time similar for "unknown user" and "wrong password".
DUMMY_HASH = generate_password_hash("not-a-real-password")

# Simple in-memory login throttling (resets when the server restarts).
FAILED_LOGINS = {}          # ip address -> list of failure timestamps
MAX_ATTEMPTS = 5
WINDOW_SECONDS = 600        # 10 minutes

# Product limits
MAX_PRICE = 1_000_000       # KSh
MAX_STOCK = 100_000

# Order lifecycle: each status lists the statuses it may move to.
ALLOWED_TRANSITIONS = {
    "Pending": ["Confirmed", "Cancelled"],
    "Confirmed": ["Out for delivery", "Cancelled"],
    "Out for delivery": ["Delivered", "Cancelled"],
    "Delivered": [],
    "Cancelled": [],
}
ORDER_STATUSES = list(ALLOWED_TRANSITIONS)
ORDERS_PER_PAGE = 15


# ---------- login helpers ----------

def too_many_attempts(ip):
    now = time.time()
    recent = [t for t in FAILED_LOGINS.get(ip, []) if now - t < WINDOW_SECONDS]
    FAILED_LOGINS[ip] = recent
    return len(recent) >= MAX_ATTEMPTS


def record_failure(ip):
    FAILED_LOGINS.setdefault(ip, []).append(time.time())


def safe_next(target):
    """Only allow redirects to admin pages on this same site."""
    if target.startswith("/admin") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("admin.dashboard")


def admin_required(view):
    """Decorator: send visitors who aren't logged in to the login page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.admin is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("admin.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


# ---------- shared helpers ----------

def parse_int(text, minimum, maximum):
    """Return an int within [minimum, maximum], or None if invalid."""
    try:
        number = int(text)
    except (TypeError, ValueError):
        return None
    return number if minimum <= number <= maximum else None


def get_categories():
    return get_db().execute("SELECT id, name FROM categories ORDER BY name").fetchall()


def get_product_or_404(product_id):
    product = get_db().execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if product is None:
        abort(404)
    return product


def parse_product_form(form, category_ids):
    """Validate the product form. Returns (values, data, errors).

    values: the raw text, to refill the form after an error
    data:   cleaned values (ints are real ints), used for the database
    errors: {field: message}
    """
    values = {
        "name": " ".join(form.get("name", "").split()),
        "description": form.get("description", "").strip(),
        "price": form.get("price", "").strip(),
        "stock": form.get("stock", "").strip(),
        "category_id": form.get("category_id", "").strip(),
    }
    errors = {}

    if not 2 <= len(values["name"]) <= 120:
        errors["name"] = "Product name must be 2 to 120 characters."

    if len(values["description"]) > 1000:
        errors["description"] = "Description can be at most 1,000 characters."

    price = parse_int(values["price"], 1, MAX_PRICE)
    if price is None:
        errors["price"] = f"Enter a whole-number price from 1 to {MAX_PRICE:,} KSh."

    stock = parse_int(values["stock"], 0, MAX_STOCK)
    if stock is None:
        errors["stock"] = f"Enter a whole number from 0 to {MAX_STOCK:,}."

    category_id = parse_int(values["category_id"], 1, 10**9)
    if category_id not in category_ids:
        errors["category_id"] = "Please choose a category."

    data = {
        "name": values["name"],
        "description": values["description"],
        "price": price,
        "stock": stock,
        "category_id": category_id,
    }
    return values, data, errors


# ---------- image upload helpers ----------

def detect_image_type(header):
    """Identify an image by its first bytes. Returns 'jpg', 'png', 'webp' or None."""
    if header.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    return None


def read_image_upload(file):
    """Check the uploaded file. Returns (extension, error_message).

    (None, None) means that no file was chosen, which is fine.
    """
    if file is None or not file.filename:
        return None, None
    header = file.stream.read(12)
    file.stream.seek(0)
    extension = detect_image_type(header)
    if extension is None:
        return None, "Please upload a JPG, PNG or WebP image."
    return extension, None


def upload_folder():
    folder = os.path.join(current_app.static_folder, "images", "uploads")
    os.makedirs(folder, exist_ok=True)
    return folder


def save_image(file, extension):
    """Save under a random name. Returns the value stored in products.image."""
    filename = f"{secrets.token_hex(8)}.{extension}"
    file.save(os.path.join(upload_folder(), filename))
    return f"uploads/{filename}"


def delete_image(stored_name):
    """Delete an uploaded image. Placeholder images (not in uploads/) are never touched."""
    if not stored_name or not stored_name.startswith("uploads/"):
        return
    path = os.path.join(upload_folder(), os.path.basename(stored_name))
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


# ---------- request hooks (run for every /admin/ request) ----------

@admin_bp.before_request
def load_admin():
    """Look up the logged-in admin (if any) on every request."""
    g.admin = None
    admin_id = session.get("admin_id")
    if admin_id is not None:
        g.admin = get_db().execute(
            "SELECT id, username FROM admins WHERE id = ?", (admin_id,)
        ).fetchone()
        if g.admin is None:              # account was deleted
            session.pop("admin_id", None)


@admin_bp.after_request
def no_store(response):
    """Stop the browser keeping copies of admin pages."""
    response.headers["Cache-Control"] = "no-store"
    return response


@admin_bp.context_processor
def sidebar_counts():
    """Number of pending orders, shown as a badge in the sidebar."""
    if g.get("admin") is None:
        return {}
    pending = get_db().execute(
        "SELECT COUNT(*) FROM orders WHERE status = 'Pending'"
    ).fetchone()[0]
    return {"pending_orders": pending}


# ---------- login and logout ----------

@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.admin is not None:
        return redirect(url_for("admin.dashboard"))

    next_url = request.values.get("next", "")
    username = ""
    error = None

    if request.method == "POST":
        ip = request.remote_addr or "unknown"
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        if too_many_attempts(ip):
            error = "Too many failed attempts. Please wait 10 minutes and try again."
        else:
            admin = get_db().execute(
                "SELECT id, password_hash FROM admins WHERE username = ?", (username,)
            ).fetchone()

            hash_to_check = admin["password_hash"] if admin else DUMMY_HASH
            password_ok = len(password) <= 128 and check_password_hash(hash_to_check, password)

            if admin and password_ok:
                FAILED_LOGINS.pop(ip, None)
                session.clear()                    # prevents session fixation
                session["admin_id"] = admin["id"]
                session.permanent = True           # expires after 2 hours
                return redirect(safe_next(next_url))

            record_failure(ip)
            error = "Incorrect username or password."

    return render_template(
        "admin/login.html", error=error, username=username, next_url=next_url
    )


@admin_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("admin.login"))


# ---------- dashboard ----------

def last_seven_days(db):
    """Order value per day for the last 7 days (Nairobi time), cancelled orders excluded."""
    today = (datetime.now(timezone.utc) + timedelta(hours=3)).date()
    start = today - timedelta(days=6)

    rows = db.execute(
        """
        SELECT date(created_at, '+3 hours') AS day,
               COUNT(*)   AS orders,
               SUM(total) AS value
        FROM orders
        WHERE status != 'Cancelled' AND date(created_at, '+3 hours') >= ?
        GROUP BY day
        """,
        (start.isoformat(),),
    ).fetchall()
    by_day = {row["day"]: row for row in rows}

    days = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        row = by_day.get(day.isoformat())
        days.append({
            "label": day.strftime("%a"),
            "date": day.strftime("%d %b"),
            "orders": row["orders"] if row else 0,
            "value": row["value"] if row else 0,
        })

    peak = max(d["value"] for d in days) or 1
    for d in days:
        d["pct"] = round(d["value"] / peak * 100)
    return days


@admin_bp.route("/")
@admin_required
def dashboard():
    db = get_db()

    stats = db.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM orders
              WHERE date(created_at, '+3 hours') = date('now', '+3 hours'))   AS orders_today,
            (SELECT COUNT(*) FROM orders WHERE status = 'Pending')            AS pending,
            (SELECT COALESCE(SUM(total), 0) FROM orders
              WHERE status = 'Delivered'
                AND strftime('%Y-%m', created_at, '+3 hours')
                    = strftime('%Y-%m', 'now', '+3 hours'))                   AS revenue_month,
            (SELECT COALESCE(SUM(total), 0) FROM orders
              WHERE status = 'Delivered')                                     AS revenue_total,
            (SELECT COALESCE(SUM(total), 0) FROM orders
              WHERE status IN ('Pending', 'Confirmed', 'Out for delivery'))   AS open_value,
            (SELECT COUNT(*) FROM products WHERE stock <= 5)                  AS low_stock
        """
    ).fetchone()

    top_products = db.execute(
        """
        SELECT oi.product_name AS name,
               SUM(oi.quantity) AS units,
               SUM(oi.quantity * oi.unit_price) AS revenue
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        WHERE o.status != 'Cancelled'
        GROUP BY oi.product_name
        ORDER BY units DESC, revenue DESC
        LIMIT 5
        """
    ).fetchall()

    recent_orders = db.execute(
        """
        SELECT id, customer_name, total, status, created_at
        FROM orders
        ORDER BY created_at DESC, id DESC
        LIMIT 5
        """
    ).fetchall()

    week = last_seven_days(db)

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        top_products=top_products,
        recent_orders=recent_orders,
        week=week,
        week_orders=sum(d["orders"] for d in week),
        week_value=sum(d["value"] for d in week),
    )


# ---------- product management ----------

@admin_bp.route("/products")
@admin_required
def products():
    q = request.args.get("q", "").strip()[:100]

    sql = """
        SELECT p.id, p.name, p.price, p.stock, p.image, c.name AS category
        FROM products p
        JOIN categories c ON c.id = p.category_id
    """
    params = []
    if q:
        sql += " WHERE p.name LIKE ?"
        params.append(f"%{q}%")
    sql += " ORDER BY p.id DESC"

    rows = get_db().execute(sql, params).fetchall()
    return render_template("admin/products.html", products=rows, q=q)


@admin_bp.route("/products/new", methods=["GET", "POST"])
@admin_required
def product_new():
    db = get_db()
    categories = get_categories()
    values = {"name": "", "description": "", "price": "", "stock": "0", "category_id": ""}
    errors = {}

    if request.method == "POST":
        values, data, errors = parse_product_form(
            request.form, {c["id"] for c in categories}
        )
        image_file = request.files.get("image")
        extension, image_error = read_image_upload(image_file)
        if image_error:
            errors["image"] = image_error

        if not errors:
            image_name = save_image(image_file, extension) if extension else None
            try:
                db.execute(
                    """
                    INSERT INTO products (name, description, price, stock, image, category_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (data["name"], data["description"], data["price"], data["stock"],
                     image_name, data["category_id"]),
                )
                db.commit()
            except sqlite3.Error:
                db.rollback()
                delete_image(image_name)
                flash("Could not save the product. Please try again.", "error")
            else:
                flash(f"Product '{data['name']}' was added.", "success")
                return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        mode="new", product=None, values=values, errors=errors, categories=categories,
    )


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(product_id):
    db = get_db()
    product = get_product_or_404(product_id)
    categories = get_categories()
    errors = {}
    values = {
        "name": product["name"],
        "description": product["description"],
        "price": str(product["price"]),
        "stock": str(product["stock"]),
        "category_id": str(product["category_id"]),
    }

    if request.method == "POST":
        values, data, errors = parse_product_form(
            request.form, {c["id"] for c in categories}
        )
        image_file = request.files.get("image")
        extension, image_error = read_image_upload(image_file)
        if image_error:
            errors["image"] = image_error

        if not errors:
            new_image = save_image(image_file, extension) if extension else None
            try:
                db.execute(
                    """
                    UPDATE products
                    SET name = ?, description = ?, price = ?, stock = ?,
                        category_id = ?, image = ?
                    WHERE id = ?
                    """,
                    (data["name"], data["description"], data["price"], data["stock"],
                     data["category_id"], new_image or product["image"], product_id),
                )
                db.commit()
            except sqlite3.Error:
                db.rollback()
                delete_image(new_image)
                flash("Could not save your changes. Please try again.", "error")
            else:
                if new_image:
                    delete_image(product["image"])     # remove the replaced file
                flash(f"Product '{data['name']}' was updated.", "success")
                return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        mode="edit", product=product, values=values, errors=errors, categories=categories,
    )


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def product_delete(product_id):
    db = get_db()
    product = get_product_or_404(product_id)

    # Old orders keep the product name and price (order_items.product_id becomes NULL).
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    delete_image(product["image"])

    flash(f"Product '{product['name']}' was deleted.", "success")
    return redirect(url_for("admin.products"))


# ---------- order management ----------

@admin_bp.route("/orders")
@admin_required
def orders():
    db = get_db()

    status = request.args.get("status", "")
    if status not in ORDER_STATUSES:
        status = ""
    q = request.args.get("q", "").strip()[:100]
    page = parse_int(request.args.get("page", "1"), 1, 100000) or 1

    # Build the WHERE clause from fixed strings; the values go in params.
    conditions = []
    params = []

    if status:
        conditions.append("o.status = ?")
        params.append(status)

    if q:
        ref = q.upper().removeprefix("SE-")
        order_id = int(ref) if ref.isdigit() and len(ref) <= 9 else -1

        phone_term = q.replace(" ", "")
        if phone_term.startswith("0"):
            phone_term = phone_term[1:]        # 0712... also matches +254712...

        parts = ["o.customer_name LIKE ?", "o.id = ?"]
        params.extend([f"%{q}%", order_id])
        if phone_term:
            parts.append("o.phone LIKE ?")
            params.append(f"%{phone_term}%")
        conditions.append("(" + " OR ".join(parts) + ")")

    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""

    total = db.execute(f"SELECT COUNT(*) FROM orders o{where}", params).fetchone()[0]
    pages = max(1, -(-total // ORDERS_PER_PAGE))     # ceiling division
    page = min(page, pages)

    rows = db.execute(
        f"""
        SELECT o.id, o.customer_name, o.phone, o.total, o.status, o.created_at,
               (SELECT COALESCE(SUM(quantity), 0)
                  FROM order_items WHERE order_id = o.id) AS item_count
        FROM orders o{where}
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT ? OFFSET ?
        """,
        params + [ORDERS_PER_PAGE, (page - 1) * ORDERS_PER_PAGE],
    ).fetchall()

    counts = {
        r["status"]: r["n"]
        for r in db.execute("SELECT status, COUNT(*) AS n FROM orders GROUP BY status")
    }

    return render_template(
        "admin/orders.html",
        orders=rows, statuses=ORDER_STATUSES, counts=counts,
        all_count=sum(counts.values()),
        status=status, q=q, page=page, pages=pages, total=total,
    )


@admin_bp.route("/orders/<int:order_id>")
@admin_required
def order_detail(order_id):
    db = get_db()

    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        abort(404)

    items = db.execute(
        """
        SELECT product_id, product_name, unit_price, quantity
        FROM order_items WHERE order_id = ? ORDER BY id
        """,
        (order_id,),
    ).fetchall()

    return render_template(
        "admin/order_detail.html",
        order=order, items=items, next_statuses=ALLOWED_TRANSITIONS[order["status"]],
    )


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def order_update_status(order_id):
    db = get_db()
    new_status = request.form.get("status", "")
    ref = f"SE-{order_id:05d}"
    back = redirect(url_for("admin.order_detail", order_id=order_id))

    try:
        db.execute("BEGIN IMMEDIATE")          # one change at a time

        order = db.execute(
            "SELECT id, status FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if order is None:
            db.rollback()
            abort(404)

        if new_status not in ALLOWED_TRANSITIONS[order["status"]]:
            db.rollback()
            flash(f"An order that is '{order['status']}' can't be changed to "
                  f"'{new_status}'.", "error")
            return back

        # "AND status = ?" makes sure nobody changed the order since we read it.
        updated = db.execute(
            "UPDATE orders SET status = ? WHERE id = ? AND status = ?",
            (new_status, order_id, order["status"]),
        )
        if updated.rowcount != 1:
            db.rollback()
            flash("This order was just changed. Please check its status and try again.",
                  "warning")
            return back

        if new_status == "Cancelled":
            # Return the items to stock (skipping products that were deleted).
            items = db.execute(
                """
                SELECT product_id, quantity FROM order_items
                WHERE order_id = ? AND product_id IS NOT NULL
                """,
                (order_id,),
            ).fetchall()
            for item in items:
                db.execute(
                    "UPDATE products SET stock = stock + ? WHERE id = ?",
                    (item["quantity"], item["product_id"]),
                )

        db.commit()

    except sqlite3.Error:
        db.rollback()
        flash("Something went wrong while updating the order. Please try again.", "error")
        return back

    if new_status == "Cancelled":
        flash(f"Order {ref} was cancelled and its items were returned to stock.", "success")
    else:
        flash(f"Order {ref} is now '{new_status}'.", "success")
    return back