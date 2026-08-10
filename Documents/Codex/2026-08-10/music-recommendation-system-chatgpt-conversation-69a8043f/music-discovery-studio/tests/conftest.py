"""Set an isolated SQLite URL before application modules are imported during tests."""

import os
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(ROOT / 'test_music_discovery.db').as_posix()}")
os.environ.setdefault("SESSION_SECRET", "test-session-secret-not-for-production")

from app.security import rate_limiter


@pytest.fixture(autouse=True)
def reset_rate_limits():
    rate_limiter.reset()
