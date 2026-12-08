# ShopEase Kenya 🇰🇪

A full-stack e-commerce web application for Kenyan small businesses, built with **Python, Flask and SQLite**.

Customers can browse products, add items to their shopping cart and place cash-on-delivery orders. Shop owners can manage products, inventory and customer orders through a secure admin dashboard.

> **Portfolio project:** All products, names, phone numbers and addresses are fictional demo data. M-Pesa (Daraja API) payments are planned but not yet implemented.

<!-- Replace with your deployed application URL -->
**Live Demo:** Coming soon

**Source Code:** [GitHub Repository](https://github.com/moharps/shopease-kenya)

---

## Screenshots

### Customer Experience

| Homepage | Product Catalogue |
|---|---|
| ![Homepage](docs/screenshots/01-home.png) | ![Products](docs/screenshots/02-products.png) |

| Product Details | Shopping Cart |
|---|---|
| ![Product details](docs/screenshots/03-product-detail.png) | ![Cart](docs/screenshots/04-cart.png) |

| Checkout | Mobile Menu |
|---|---|
| ![Checkout](docs/screenshots/05-checkout.png) | ![Mobile menu](docs/screenshots/09-mobile-menu.png) |

### Admin Dashboard

| Dashboard | Order Management |
|---|---|
| ![Admin dashboard](docs/screenshots/06-admin-dashboard.png) | ![Admin orders](docs/screenshots/07-admin-orders.png) |

**Product Management**

![Admin product form](docs/screenshots/08-admin-product-form.png)

---

## Features

### 🛍️ Customer Features

- Homepage with product categories and new arrivals.
- Product catalogue with category filtering, search, price range, stock filtering and sorting.
- Individual product pages with stock availability and related products.
- Session-based shopping cart (add, update and remove products).
- Server-side checkout validation.
- Kenyan phone number validation supporting formats such as `0712 345 678` and `+254712345678`.
- Order confirmation with a unique reference number (e.g. `SE-00012`).
- Responsive design with mobile navigation.
- Keyboard-friendly navigation and custom error pages.
- Prices displayed in Kenyan Shillings (KSh).
- Cash-on-delivery payment option.

### 🔐 Admin Features

- Secure administrator authentication.
- Password hashing and session management.
- Automatic admin session timeout.
- Login throttling against repeated failed login attempts.
- Dashboard analytics, including:
  - Orders placed today.
  - Pending orders.
  - Total revenue.
  - Orders awaiting delivery.
  - Low-stock products.
  - Seven-day order chart.
  - Top-selling products.
- Product management:
  - Add new products.
  - Edit product details.
  - Delete products.
  - Upload product images.
  - Manage inventory.
- Order management:
  - Search orders.
  - Filter by order status.
  - Paginate order results.
  - Update order statuses.
  - Contact customers through phone and WhatsApp shortcuts.
- Automatic stock restoration when an order is cancelled.

**Order workflow:**

`Pending → Confirmed → Out for delivery → Delivered`

Cancelling an order restores the ordered quantities to inventory.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python 3, Flask |
| Templates | Jinja2 |
| Database | SQLite |
| Database access | Python `sqlite3` |
| Authentication | Werkzeug password hashing |
| Version control | Git and GitHub |
| Development environment | Visual Studio Code |

### Useful Documentation

- [Python Documentation](https://docs.python.org/3/)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLite Documentation](https://www.sqlite.org/docs.html)
- [Jinja Documentation](https://jinja.palletsprojects.com/)
- [Werkzeug Documentation](https://werkzeug.palletsprojects.com/)
- [Git Documentation](https://git-scm.com/doc)
- [Visual Studio Code](https://code.visualstudio.com/)

---

## System Architecture

The application follows a server-side rendering architecture using Flask and Jinja2.

```text
Browser
  |
  | HTTP Requests
  v
Flask Application
  |
  |-- Shop Routes
  |-- Cart Routes
  |-- Checkout Routes
  |-- Admin Routes
  |
  v
SQLite Database
(instance/shopease.db)
```

### How It Works

- Flask handles HTTP requests and application logic.
- Jinja2 renders HTML pages on the server.
- JavaScript provides additional frontend interactions.
- SQLite stores products, categories, administrators, orders and order items.
- The shopping cart is maintained in a signed session cookie.
- Product prices are retrieved from the database rather than trusted from browser submissions.
- Orders are processed inside a database transaction. Order creation, order items and inventory updates succeed together or are rolled back.
- Order items retain snapshots of product names and prices, preserving historical order information even if products are subsequently edited or deleted.

---

## Database Design

The application uses SQLite with relational database tables.

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : contains
    ORDERS ||--|{ ORDER_ITEMS : includes
    PRODUCTS ||--o{ ORDER_ITEMS : "sold as"

    ADMINS {
        int id PK
        text username
        text password_hash
    }

    CATEGORIES {
        int id PK
        text name
        text slug
    }

    PRODUCTS {
        int id PK
        text name
        int price
        int stock
        int category_id FK
    }

    ORDERS {
        int id PK
        text customer_name
        text phone
        text address
        int total
        text status
    }

    ORDER_ITEMS {
        int id PK
        int order_id FK
        int product_id FK
        text product_name
        int unit_price
        int quantity
    }
```

---

## Security Implementation

Security is an important part of ShopEase Kenya.

The application implements:

- **Password hashing:** Passwords are hashed using Werkzeug's password hashing functionality (scrypt), with salts.
- **SQL injection protection:** Parameterized SQL queries are used.
- **Input validation:** User input is validated on the server.
- **CSRF protection:** POST forms include CSRF tokens.
- **Session security:** Signed sessions use HttpOnly and SameSite cookie settings.
- **Session timeout:** Administrator sessions expire after two hours.
- **Access control:** Administrative routes require authentication.
- **Login protection:** Failed login attempts are throttled and generic error messages are used.
- **Secure file uploads:** Uploaded images are checked by file content, size-limited and saved using random filenames.
- **Environment configuration:** The application secret key is obtained from an environment variable rather than committed to GitHub.
- **Payment security:** No payment card or M-Pesa credentials are stored.

---

## Getting Started

### Prerequisites

- Python 3.10 or newer.
- Git.
- Visual Studio Code (recommended).

### 1. Clone the Repository

```bash
git clone https://github.com/moharps/shopease-kenya.git
cd shopease-kenya
```

### 2. Create a Virtual Environment

**Windows (PowerShell)**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Initialize the Demo Database

```bash
python setup_demo.py --orders
```

This creates the database, 14 sample products and placeholder images. The optional `--orders` argument adds 20 demo orders for testing dashboard analytics.

### 5. Create an Administrator Account

```bash
flask --app app create-admin
```

Choose your own administrator username and password.

There are no default administrator credentials.

### 6. Run the Application

```bash
python app.py
```

Open your browser:

**Shop:** http://127.0.0.1:5000

**Admin Login:** http://127.0.0.1:5000/admin/login

> Run the demo setup again to reset the demo database. The script asks for confirmation before resetting.

---

## Configuration

The application uses environment variables for sensitive configuration.

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs session cookies. Must be a long random value in production. |

Generate a secure secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set it before running the application.

**PowerShell:**

```powershell
$env:SECRET_KEY="your-generated-secret-key"
```

**macOS / Linux:**

```bash
export SECRET_KEY="your-generated-secret-key"
```

Never commit production secrets to GitHub.

---

## Project Structure

```text
shopease-kenya/
│
├── app.py
├── config.py
├── db.py
├── schema.sql
├── seed.sql
├── setup_demo.py
├── make_placeholders.py
├── seed_orders.py
├── requirements.txt
│
├── routes/
│   ├── shop.py
│   ├── cart.py
│   ├── checkout.py
│   └── admin.py
│
├── templates/
│   ├── shop/
│   ├── cart/
│   ├── checkout/
│   ├── admin/
│   └── errors/
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── instance/
│   └── shopease.db
│
└── docs/
    └── screenshots/
```

---

## Known Limitations and Future Improvements

The following features are planned for future development:

- [ ] M-Pesa payments using the [Safaricom Daraja API](https://developer.safaricom.co.ke/).
- [ ] Email and SMS order notifications.
- [ ] Delivery tracking.
- [ ] Customer registration and login.
- [ ] Customer order history.
- [ ] Automated unit and integration tests.
- [ ] Persistent login throttling using a shared storage system.
- [ ] PostgreSQL migration for larger deployments.
- [ ] Production deployment and monitoring.

### Future Payment Integration

M-Pesa STK Push integration is planned using Safaricom's Daraja API.

This will allow customers to initiate payments directly from their phones using M-Pesa.

**Note:** M-Pesa integration is not currently implemented.

---

## Author

**Mohamed Hassan Abdi (Moharps Tech)**

Computer Science Student | Python Developer | Full-Stack Developer

- GitHub: [@moharps](https://github.com/moharps)
- Portfolio: [Moharps Tech](https://github.com/moharps)

---

*ShopEase Kenya is an educational portfolio project developed to demonstrate practical full-stack web development, database design, application security and e-commerce workflows.*