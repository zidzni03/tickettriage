# ADR: TicketTriage Security Remediation (Round 1)

- **Date:** 2026-08-13
- **Decision:** Bounded proceed (per council verdict) — apply the cheap, real,
  free-tier-viable security fixes now; document the identity / GDPR / infra-heavy
  items as accepted risk.

## What changed (Round 1, DO-now list)

| Finding | Fix |
|---|---|
| H2 — admin endpoints open by default | `ALLOW_ANONYMOUS_ADMIN` default flipped to `False`; `require_admin` rejects (401) when `ADMIN_API_KEY` is unset and no SWA principal is present; key compare now constant-time `hmac.compare_digest`. |
| H1 — anonymous PII exposure | `GET /api/tickets` returns a PII-redacted list (`redacted_view`: strips `email`, `description`, `name`); the email enumeration filter is dropped from public callers; `GET /api/tickets/{id}` and `/admin` are auth-gated at the SWA edge (`staticwebapp.config.json`). |
| H6 — API never deployed | `api_location` fixed from empty to `"api"` in the Azure SWA workflow. |
| H5 — abuse / flood | In-memory per-IP fixed-window rate limit (20 req / 60 s) on `POST /api/tickets`; request-body size cap (64 KB); honeypot hidden field (`website`) rejects automated submissions without persisting. |
| One-liners | No exception details echoed in 500 bodies; `GET/PATCH /api/tickets/{id}` validates the id is UUID-shaped; unused `PUT` method removed from `ticket_item`; query substring lengths capped. |
| CI hardening | `actions/checkout` and `Azure/static-web-apps-deploy` pinned to commit SHAs; `permissions: contents: read`; the SWA deploy token is not exposed to fork PRs; Dependabot (github-actions + pip) and CodeQL (python + javascript) added. |
| Headers | `Strict-Transport-Security`, a restrictive `Content-Security-Policy`, and `Permissions-Policy` added to `globalHeaders`. |

## Deferred items (accepted risk for free tier) — DO NOT wire without a paid/standalone host

These are intentionally *not* implemented on Azure Static Web Apps Free:

1. **Managed identity + Key Vault for Cosmos/AI credentials** — SWA Free exposes no
   usable Function managed identity. Requires a standalone Consumption Functions app
   (pay-per-use) or SWA Standard. Until then, admin secret lives in an App Setting.
2. **GDPR compliance path** — no erasure/delete endpoint, no retention TTL on stored
   tickets, no consent checkbox at submit, no explicit AI-subprocessor residency note.
   Tickets containing personal data (name, email, description) are retained
   indefinitely.
3. **Audit trail with identity/IP** — status updates record `by: admin` but not which
   admin or from which IP. Rate-limiter counts are in-memory only and lost on restart.
4. **Budget/cost metric alerts + 429-aware fallback signalling** — no Azure budget
   alerts configured; classifier timeouts are silent.

## Explicitly out of scope on free tier (DON'T)

- SWA-Function managed identity
- Private endpoints / network isolation
- Front Door / WAF rate limiting (replaced by the in-app per-IP throttle)
- A paid CAPTCHA (documented recommendation: Cloudflare Turnstile, free tier, wire
  when a submit flood is actually observed)

## Migration path (when a paid/standalone host exists)

Rehost the API on a standalone Consumption Functions app → enable managed identity →
move credentials to Key Vault → add GDPR delete/retention → add audit identity → add
budget alerts. The in-app throttle and honeypot remain useful regardless of host.
