"""Small, environment-driven settings layer for local SQLite and future PostgreSQL."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_URL = f"sqlite:///{(ROOT / 'music_discovery.db').as_posix()}"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
APP_ENV = os.getenv("APP_ENV", "development").lower()
IS_PRODUCTION = APP_ENV in {"production", "prod"}
DEFAULT_SESSION_SECRET = "development-only-change-me"
SESSION_SECRET = os.getenv("SESSION_SECRET", DEFAULT_SESSION_SECRET)
SESSION_HTTPS_ONLY = os.getenv("SESSION_HTTPS_ONLY", "false").lower() == "true"
SESSION_MAX_AGE = 60 * 60 * 24 * 14
GUEST_COOKIE_NAME = "md_guest"
GUEST_COOKIE_MAX_AGE = 60 * 60 * 24 * 180
CSRF_COOKIE_NAME = "md_csrf"
CSRF_COOKIE_MAX_AGE = SESSION_MAX_AGE

if IS_PRODUCTION and (SESSION_SECRET == DEFAULT_SESSION_SECRET or len(SESSION_SECRET) < 32):
    raise RuntimeError("SESSION_SECRET must be a unique value of at least 32 characters in production.")
if IS_PRODUCTION and not SESSION_HTTPS_ONLY:
    raise RuntimeError("SESSION_HTTPS_ONLY must be true in production.")
