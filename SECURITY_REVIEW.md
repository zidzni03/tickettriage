# TicketTriage — Application Security Review

Scope: full codebase as of commit `5f7ccba` (frontend static SPA, Azure Functions Python API, Cosmos DB, Azure AI Language). Findings are grounded in the actual code, not the README's stated security posture.

## Summary

| Severity | Count |
|----------|-------|
| High     | 3 |
| Medium   | 4 |
| Low      | 4 |

Strengths already present (verified in code):
- No committed secrets. `.gitignore` correctly excludes `api/local.settings.json` / `.env`. Only config references and `.sample` files are tracked.
- Consistent HTML escaping (`esc()`) on all user-supplied fields in `admin.js` / `submit.js` → low XSS risk.
- Parameterised Cosmos SQL (`repository.py`) → no injection into queries.
- Field length/format validation (`models.py`), JSON-only body parsing, `Cache-Control: no-store`, `nosniff` + `X-Frame-Options: DENY` headers.
- Admin `x-admin-key` is typed per-session in a `type=password` field and never hardcoded into the bundle.

---

## HIGH

### H1 — All ticket PII is readable by anonymous users
`GET /api/tickets` and `GET /api/tickets/{id}` return every ticket, including **name, email, and free-text description**, and `staticwebapp.config.json` sets `"route": "/api/*", "allowedRoles": ["anonymous"]`. The `email=` list filter also allows querying by requester to enumerate tickets.
- The submit path needs anonymous `POST`, but the *list/read of the full inbox* should be admin-only.
- Fix: lock read endpoints behind SWA role-based access — e.g. `{ "route": "/api/tickets", "methods": ["GET"], "allowedRoles": ["admin"] }` in `staticwebapp.config.json`, plus a guard in `require_admin` for GETs. Keep `POST /api/tickets` anonymous.

### H2 — Admin authorisation relies solely on a client-side shared secret
`require_admin` (`http.py`) accepts the `x-admin-key` header typed into the browser; there is **no SWA `allowedRoles` on the admin routes**. Anyone possessing the key has full admin. The README notes SWA built-in auth is "the production answer" but it is not wired up.
- Fix: enable Azure Static Web Apps authentication, define an `admin` role, and lock `/api/tickets/{id}` PATCH + `/admin` behind it. Treat `x-admin-key` as a fallback only.

### H3 — `ALLOW_ANONYMOUS_ADMIN` defaults to `True`
If `ADMIN_API_KEY` is not set (the default configuration), admin PATCH on `/api/tickets/{id}` is **completely open to anyone**. `/api/health` warns about it, but the default should be safe.
- Fix: default `allow_anonymous_admin=False`. When unset and no key is configured, admin actions should return 401 with a clear message rather than opening.

---

## MEDIUM

### M1 — No rate limiting / anti-abuse on ticket submission
`POST /api/tickets` is anonymous, unthrottled, and triggers Cosmos writes plus (when configured) paid Azure AI Language calls. An attacker can spam to exhaust the free-tier RU / AI quota (denial-of-service on a free-tier app) or fill storage with junk.
- Fix: add a simple per-IP or per-recipient rate limit (in-memory counter keyed on the Azure Functions `ClientIP` binding, or a shared-cache throttle), plus a CAPTCHA/honeypot on the form.

### M2 — Internal exception text leaked to clients
`tickets/__init__.py` and `ticket_item/__init__.py` return `f"Could not save the ticket: {exc}"` / `f"Could not update the ticket: {exc}"`, echoing raw exception text (could reveal Cosmos endpoints, SDK internals, or account details).
- Fix: return a generic 500 message and log the exception server-side only.

### M3 — Missing Content-Security-Policy and HSTS headers
`staticwebapp.config.json` sets `nosniff`, `X-Frame-Options`, `Referrer-Policy` but **no `Content-Security-Policy`** and no `Strict-Transport-Security`. A CSP would meaningfully harden against any future XSS/DOM-injection.
- Fix: add e.g.
  `"Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'self'; frame-ancestors 'none'"`
  and `"Strict-Transport-Security": "max-age=31536000; includeSubDomains"`.

### M4 — `/api/health` is public reconnaissance surface
Anonymous users can read storage backend, classifier chain, AI config status, and ticket statistics — useful for targeting.
- Fix: keep `/api/health` internal or restrict to an admin/ops role; don't expose storage mode / config flags publicly.

---

## LOW / DESIGN

- **L1 — Primary/account keys rather than managed identity.** `CosmosTicketRepository` uses `credential=settings.cosmos_key` and the classifier uses `LANGUAGE_KEY` (plain subscription keys). The overview's "System-Assigned Managed Identity + RBAC" covers only Key Vault access; the data-plane still ships keys. If the brief requires least-privilege, switch Cosmos to AAD/managed-identity auth (`azure.identity` + `DefaultAzureCredential`) so `COSMOS_KEY` can be removed.
- **L2 — Unpinned dependencies.** `requirements.txt` uses `>=` for all packages; pin exact versions for reproducible, auditable builds.
- **L3 — Timing-unsafe admin-key comparison.** `supplied != settings.admin_api_key` is not constant-time; use `hmac.compare_digest`.
- **L4 — No PII retention/erasure policy.** Tickets store name + email indefinitely with no lifecycle; add retention/`DELETE` and note GDPR/privacy handling in the report. Encryption at rest relies on Cosmos defaults only.

---

## Recommended fix order
1. H1 + H2: enforce SWA role-based auth on admin + ticket-read routes (`staticwebapp.config.json`).
2. H3: default `ALLOW_ANONYMOUS_ADMIN` to `False`.
3. M1: rate-limit `POST /api/tickets`.
4. M2–M4: generic errors, add CSP/HSTS, restrict health.
5. L1–L4 as hardening pass.
