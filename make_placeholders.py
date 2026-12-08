import os
import sqlite3

# slug -> (gradient start, gradient end, icon)
STYLES = {
    "electronics":   ("#38bdf8", "#1e3a8a", "🎧"),
    "home-kitchen":  ("#fbbf24", "#b45309", "🍳"),
    "fashion":       ("#f472b6", "#9d174d", "👜"),
    "groceries":     ("#4ade80", "#166534", "☕"),
    "beauty-care":   ("#c4b5fd", "#6d28d9", "🧴"),
}
DEFAULT_STYLE = ("#9ca3af", "#374151", "🛍️")

SVG_TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{start}"/>
      <stop offset="1" stop-color="{end}"/>
    </linearGradient>
  </defs>
  <rect width="600" height="450" fill="url(#g)"/>
  <circle cx="300" cy="225" r="130" fill="#ffffff" fill-opacity="0.18"/>
  <text x="300" y="225" font-size="130" text-anchor="middle"
        dominant-baseline="central">{icon}</text>
</svg>
"""

os.makedirs("static/images", exist_ok=True)

conn = sqlite3.connect("instance/shopease.db")
conn.row_factory = sqlite3.Row

rows = conn.execute("""
    SELECT p.id, c.slug
    FROM products p
    JOIN categories c ON c.id = p.category_id
""").fetchall()

for row in rows:
    start, end, icon = STYLES.get(row["slug"], DEFAULT_STYLE)
    filename = f"product-{row['id']}.svg"

    with open(os.path.join("static", "images", filename), "w", encoding="utf-8") as f:
        f.write(SVG_TEMPLATE.format(start=start, end=end, icon=icon))

    conn.execute("UPDATE products SET image = ? WHERE id = ?", (filename, row["id"]))

conn.commit()
conn.close()
print(f"Created {len(rows)} placeholder images in static/images/")