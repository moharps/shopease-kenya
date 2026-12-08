import re
import sqlite3

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,30}$")


def get_db():
    """Open one database connection per request and reuse it."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row          # rows behave like dictionaries
        g.db.execute("PRAGMA foreign_keys = ON")  # SQLite ignores FKs unless enabled
    return g.db


def close_db(e=None):
    """Close the connection when the request ends."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def run_sql_file(filename):
    db = get_db()
    with current_app.open_resource(filename) as f:
        db.executescript(f.read().decode("utf-8"))
    db.commit()


@click.command("init-db")
def init_db_command():
    """Create all tables (this deletes existing data)."""
    run_sql_file("schema.sql")
    click.echo("Initialized the database.")


@click.command("seed-db")
def seed_db_command():
    """Insert sample categories and products."""
    run_sql_file("seed.sql")
    click.echo("Sample data added.")


@click.command("create-admin")
@click.option("--username", prompt="Admin username")
@click.password_option()   # asks twice and hides what you type
def create_admin_command(username, password):
    """Create an administrator account with a hashed password."""
    username = username.strip().lower()

    if not USERNAME_RE.match(username):
        raise click.ClickException(
            "Username must be 3 to 30 characters: letters, numbers or underscore."
        )
    if len(password) < 10:
        raise click.ClickException("Password must be at least 10 characters.")

    db = get_db()
    try:
        db.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise click.ClickException(f"The username '{username}' already exists.")

    click.echo(f"Admin '{username}' created. Log in at /admin/login")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(seed_db_command)
    app.cli.add_command(create_admin_command)