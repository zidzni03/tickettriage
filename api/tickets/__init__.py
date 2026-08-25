"""
GET  /api/tickets   list tickets, with optional filters (PII-redacted for anonymous)
POST /api/tickets   submit a new ticket (classified on the way in)
"""

import logging

import azure.functions as func

from shared.classifier import classify
from shared.config import get_settings
from shared.http import (
    check_rate_limit,
    error_response,
    honeypot_triggered,
    json_response,
    read_json,
    request_is_authenticated,
)
from shared.models import build_ticket, redacted_view, validate_new_ticket
from shared.repository import get_repository

log = logging.getLogger("tickettriage.tickets")


def main(req: func.HttpRequest) -> func.HttpResponse:
    settings = get_settings()
    repo = get_repository(settings)

    if req.method == "GET":
        # Read access is auth-gated at the SWA edge (staticwebapp.config.json).
        # Defence in depth: cap query substring lengths, drop the email
        # enumeration filter for anonymous callers, and redact PII from any
        # list that reaches an anonymous caller.
        authenticated = request_is_authenticated(req, settings)

        def cap(v: str) -> str:
            return v[: settings.max_query_len]

        try:
            limit = int(req.params.get("limit") or settings.max_page_size)
        except ValueError:
            return error_response("limit must be a whole number.", 400)
        limit = max(1, min(limit, settings.max_page_size))

        email = cap(req.params.get("email", "").strip()) if authenticated else ""

        items = repo.list(
            category=cap(req.params.get("category", "").strip()),
            status=cap(req.params.get("status", "").strip()),
            email=email,
            search=cap(req.params.get("q", "").strip()),
            limit=limit,
        )
        if not authenticated:
            items = [redacted_view(t) for t in items]
        return json_response({"count": len(items), "items": items})

    # ---- POST -------------------------------------------------------
    throttled = check_rate_limit(req, settings)
    if throttled is not None:
        return throttled

    try:
        body = read_json(req, settings)
    except ValueError as exc:
        return error_response(str(exc), 400)

    if honeypot_triggered(body, settings):
        # The honeypot field is a hidden field real users never fill, so only
        # automated submissions trip it. Reject without touching the store.
        return error_response("Invalid request.", 400)

    cleaned, errors = validate_new_ticket(body)
    if errors:
        return error_response("Please correct the highlighted fields.", 400, errors)

    classification = classify(cleaned["title"], cleaned["description"], settings)
    ticket = build_ticket(cleaned, classification)

    try:
        created = repo.create(ticket)
    except Exception:  # noqa: BLE001 - never leak exception details to clients
        log.exception("Failed to persist ticket")
        return error_response("Could not save the ticket. Please try again.", 500)

    return json_response(created, 201, {"Location": f"/api/tickets/{created['id']}"})
