import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# On the live server we set SHOPEASE_ENV=production. In production the app
# refuses to start without a strong SECRET_KEY (see the check at the bottom).
IS_PRODUCTION = os.environ.get("SHOPEASE_ENV") == "production"


class Config:
    # Signs session cookies. The fallback is for local development only.
    SECRET_KEY = os.environ.get("SECRET_KEY") or ("" if IS_PRODUCTION else "dev-only-change-me")

    # The SQLite database file lives in the instance/ folder.
    DATABASE = os.path.join(BASE_DIR, "instance", "shopease.db")

    CURRENCY = "KSh"

    # Session cookie hardening
    SESSION_COOKIE_HTTPONLY = True        # JavaScript cannot read the cookie
    SESSION_COOKIE_SAMESITE = "Lax"       # not sent on cross-site POST requests
    SESSION_COOKIE_SECURE = IS_PRODUCTION  # HTTPS only on the live site

    # An admin who logs in stays signed in for at most this long.
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    # Reject any request larger than 2 MB (this limits image uploads).
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024


if IS_PRODUCTION and len(Config.SECRET_KEY) < 32:
    raise RuntimeError(
        "SECRET_KEY is missing or too short. "
        "Set it to a random value of at least 32 characters."
    )