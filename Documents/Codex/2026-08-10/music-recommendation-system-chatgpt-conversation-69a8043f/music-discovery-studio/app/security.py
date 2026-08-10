"""Password and anonymous-session primitives kept separate from request handling."""

from __future__ import annotations

import hashlib
import hmac
from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from passlib.context import CryptContext

from .config import SESSION_SECRET


password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def validate_password(password: str) -> str:
    """Return a friendly validation message, or an empty string when it is strong enough."""
    if len(password) < 10:
        return "Use at least 10 characters."
    if not any(char.islower() for char in password):
        return "Add a lowercase letter."
    if not any(char.isupper() for char in password):
        return "Add an uppercase letter."
    if not any(char.isdigit() for char in password):
        return "Add a number."
    return ""


def digest_guest_token(token: str) -> str:
    """Only a keyed digest of an opaque browser cookie is stored in the database."""
    return hmac.new(SESSION_SECRET.encode(), token.encode(), hashlib.sha256).hexdigest()


class SlidingWindowRateLimiter:
    """Small in-process guard for credential endpoints; use a shared limiter when scaling out."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def retry_after(self, key: str, limit: int, window_seconds: int) -> int | None:
        now = monotonic()
        with self._lock:
            events = self._events[key]
            while events and now - events[0] >= window_seconds:
                events.popleft()
            if len(events) >= limit:
                return max(1, int(window_seconds - (now - events[0])) + 1)
            events.append(now)
        return None

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


rate_limiter = SlidingWindowRateLimiter()
