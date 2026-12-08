from flask import Blueprint, abort, render_template, request

from db import get_db

shop_bp = Blueprint("shop", __name__)

# The customer's "sort" value is only a KEY into this dictionary.
# The SQL on the right is written by us, so it is safe to put in the query.
SORT_OPTIONS = {
    "featured":   ("Featured",            "p.id ASC"),
    "newest":     ("Newest first",        "p.id DESC"),
    "price_asc":  ("Price: low to high",  "p.price ASC, p.id ASC"),
    "price_desc": ("Price: high to low",  "p.price DESC, p.id ASC"),
    "name":       ("Name: A to Z",        "p.name COLLATE NOCASE ASC"),
}
DEFAULT_SORT = "featured"


def parse_price(value):
    """Turn a query-string value into a non-negative int, or None if invalid."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


@shop_bp.route("/")
def home():
    db = get_db()

    categories = db.execute(
        """
        SELECT c.id, c.name, c.slug, COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id
        GROUP BY c.id
        ORDER BY c.name
        """
    ).fetchall()

    new_arrivals = db.execute(
        """
        SELECT p.id, p.name, p.price, p.stock, p.image, c.name AS category
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.stock > 0
        ORDER BY p.id DESC
        LIMIT 8
        """
    ).fetchall()

    return render_template(
        "shop/home.html", categories=categories, new_arrivals=new_arrivals
    )


@shop_bp.route("/products")
def products():
    db = get_db()

    categories = db.execute(
        "SELECT id, name, slug FROM categories ORDER BY name"
    ).fetchall()

    # --- Read and validate what the customer sent ---
    q = request.args.get("q", "").strip()[:100]
    sort = request.args.get("sort", DEFAULT_SORT)
    if sort not in SORT_OPTIONS:
        sort = DEFAULT_SORT
    min_price = parse_price(request.args.get("min_price"))
    max_price = parse_price(request.args.get("max_price"))
    in_stock = request.args.get("in_stock") == "1"
    slug = request.args.get("category", "").strip()

    # --- Build the query: fixed conditions, values kept in params ---
    conditions = []
    params = []
    selected_category = None

    if slug:
        selected_category = db.execute(
            "SELECT id, name, slug FROM categories WHERE slug = ?", (slug,)
        ).fetchone()
        if selected_category is None:
            abort(404)
        conditions.append("c.slug = ?")
        params.append(slug)

    if q:
        conditions.append("(p.name LIKE ? OR p.description LIKE ?)")
        like = f"%{q}%"
        params.extend([like, like])

    if min_price is not None:
        conditions.append("p.price >= ?")
        params.append(min_price)

    if max_price is not None:
        conditions.append("p.price <= ?")
        params.append(max_price)

    if in_stock:
        conditions.append("p.stock > 0")

    sql = """
        SELECT p.id, p.name, p.price, p.stock, p.image, c.name AS category
        FROM products p
        JOIN categories c ON c.id = p.category_id
    """
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY " + SORT_OPTIONS[sort][1]

    product_rows = db.execute(sql, params).fetchall()

    # Active filters (without the category), used to keep them when
    # the customer clicks a category pill.
    keep = {}
    if q:
        keep["q"] = q
    if sort != DEFAULT_SORT:
        keep["sort"] = sort
    if min_price is not None:
        keep["min_price"] = min_price
    if max_price is not None:
        keep["max_price"] = max_price
    if in_stock:
        keep["in_stock"] = 1

    filters = {
        "q": q,
        "sort": sort,
        "min_price": min_price,
        "max_price": max_price,
        "in_stock": in_stock,
    }

    return render_template(
        "shop/products.html",
        products=product_rows,
        categories=categories,
        selected_category=selected_category,
        filters=filters,
        keep=keep,
        sort_options=SORT_OPTIONS,
    )


@shop_bp.route("/products/<int:product_id>")
def product_detail(product_id):
    db = get_db()

    product = db.execute(
        """
        SELECT p.id, p.name, p.description, p.price, p.stock, p.image,
               p.category_id, c.name AS category, c.slug AS category_slug
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.id = ?
        """,
        (product_id,),
    ).fetchone()

    if product is None:
        abort(404)

    related = db.execute(
        """
        SELECT p.id, p.name, p.price, p.stock, p.image, c.name AS category
        FROM products p
        JOIN categories c ON c.id = p.category_id
        WHERE p.category_id = ? AND p.id != ?
        ORDER BY p.id
        LIMIT 4
        """,
        (product["category_id"], product_id),
    ).fetchall()

    return render_template(
        "shop/product_detail.html", product=product, related=related
    )