"""Small helpers so every function returns a consistent JSON shape."""

from __future__ import annotations

import hmac
import json
import threading
import time
from typing import Any, Dict, Optional

import azure.functions as func

JSON_HEADERS = {
    "Content-Type": "application/json",
    "Cache-Control": "no-store",
}


def json_response(payload: Any, status_code: int = 200,
                  extra_headers: Optional[Dict[str, str]] = None) -> func.HttpResponse:
    headers = dict(JSON_HEADERS)
    if extra_headers:
        headers.update(extra_headers)
    return func.HttpResponse(
        json.dumps(payload, default=str),
        status_code=status_code,
        headers=headers,
    )


def error_response(message: str, status_code: int = 400,
                   errors: Optional[Dict[str, str]] = None) -> func.HttpResponse:
    body: Dict[str, Any] = {"error": message}
    if errors:
        body["fields"] = errors
    return json_response(body, status_code)


def read_json(req: func.HttpRequest, settings=None, max_bytes: Optional[int] = None) -> Dict[str, Any]:
    """Parse a JSON body, enforcing a size cap and raising ValueError on bad input."""
    cap = max_bytes if max_bytes is not None else (getattr(settings, "max_body_bytes", 65536) if settings else 65536)
    raw = req.get_body() or b""
    if len(raw) > cap:
        raise ValueError(f"Request body too large (max {cap} bytes).")
    try:
        body = req.get_json()
    except ValueError:
        raise ValueError("Request body must be valid JSON.")
    if not isinstance(body, dict):
        raise ValueError("Request body must be a JSON object.")
    return body


def _admin_key_valid(req: func.HttpRequest, expected: str) -> bool:
    """Constant-time comparison of the x-admin-key header against the setting."""
    supplied = (req.headers.get("x-admin-key") or "").encode("utf-8")
    return hmac.compare_digest(supplied, expected.encode("utf-8"))


def request_is_authenticated(req: func.HttpRequest, settings) -> bool:
    """True when the request carries SWA auth or a valid dev admin key."""
    if req.headers.get("x-ms-client-principal"):
        return True
    if settings.admin_api_key:
        return _admin_key_valid(req, settings.admin_api_key)
    return False


def require_admin(req: func.HttpRequest, settings) -> Optional[func.HttpResponse]:
    """
    Guard admin-only endpoints (fail closed).

    Layers, in order of preference:

      1. Azure Static Web Apps built-in auth. When a user signs in, SWA injects
         an `x-ms-client-principal` header and enforces `allowedRoles` at the
         edge, so its presence is trusted as authenticated access.
      2. A shared secret in the ADMIN_API_KEY app setting, sent as `x-admin-key`.
         Kept as a dev fallback; the comparison uses a constant-time hmac.
      3. Fail closed: with neither layer available the request is REJECTED (401)
         unless allow_anonymous_admin is explicitly enabled for a local demo.
    """
    if req.headers.get("x-ms-client-principal"):
        return None

    if settings.admin_api_key:
        if not _admin_key_valid(req, settings.admin_api_key):
            return error_response("Admin key missing or incorrect.", 401)
        return None

    if not settings.allow_anonymous_admin:
        return error_response("Sign-in required for admin actions.", 401)

    return None


# ---------------------------------------------------------------------------
# In-memory per-IP fixed-window rate limiter (single instance, free tier).
# ---------------------------------------------------------------------------

class RateLimiter:
    def __init__(self, limit: int = 20, window_seconds: int = 60) -> None:
        self._limit = limit
        self._window = window_seconds
        self._lock = threading.Lock()
        self._hits: Dict[str, list] = {}

    def check(self, key: str) -> bool:
        """Return True if `key` is allowed (under the limit), False if throttled."""
        now = time.monotonic()
        cutoff = now - self._window
        with self._lock:
            hits = [t for t in self._hits.get(key, []) if t > cutoff]
            if len(hits) >= self._limit:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            return True

    def reset(self) -> None:
        """Clear all counters (used by tests)."""
        with self._lock:
            self._hits.clear()


_limiter: Optional[RateLimiter] = None
_limiter_lock = threading.Lock()


def get_rate_limiter(settings=None) -> RateLimiter:
    global _limiter
    with _limiter_lock:
        if _limiter is None:
            limit = getattr(settings, "rate_limit_per_ip", 20) if settings else 20
            window = getattr(settings, "rate_limit_window_seconds", 60) if settings else 60
            _limiter = RateLimiter(limit=limit, window_seconds=window)
        return _limiter


def client_ip(req: func.HttpRequest) -> str:
    """Best-effort client IP. SWA/Functions put it in x-forwarded-for."""
    xff = req.headers.get("x-forwarded-for", "")
    if xff:
        return xff.split(",")[0].strip()
    return req.headers.get("x-ms-client-ip", "") or "unknown"


def check_rate_limit(req: func.HttpRequest, settings) -> Optional[func.HttpResponse]:
    """Return a 429 response if the client is over the per-IP window limit."""
    limiter = get_rate_limiter(settings)
    if not limiter.check(client_ip(req)):
        return error_response("Too many requests. Please try again shortly.", 429)
    return None


def honeypot_triggered(body: Dict[str, Any], settings) -> bool:
    """Honeypot: a hidden field that real users never fill marks an automated submit."""
    field = getattr(settings, "honeypot_field", "website") or "website"
    return bool(body.get(field))
