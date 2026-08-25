# ADR: TicketTriage Security Remediation (Rounds 1-2)

- **Date:** 2026-08-13 (Round 1), 2026-08-25 (Round 2)
- **Decision:** Bounded proceed (per council verdict) — apply the cheap, real,
  free-tier-viable security fixes now; document the identity / GDPR / infra-heavy
  items as accepted risk. Round 2 reverses the Key Vault portion of that decision
  once the graded capstone brief made it a required, scored component rather than
  optional hardening.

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

## Round 2 (2026-08-25) — Key Vault reversal + M4

Round 1 deferred Key Vault entirely ("Managed identity + Key Vault for
Cosmos/AI credentials... Requires a standalone Consumption Functions app or
SWA Standard"). That call weighed Key Vault purely as security hardening. It
did not account for the actual AI-200 grading brief
(`AI_200_Capstone_Project_Brief.docx`), which lists Key Vault as a named
"Approved Technical Approach" component and scores it directly: **10 of 100
marks, "Azure key vault application."** Leaving it unbuilt was not a
security trade-off, it was 10 rubric marks left on the table on a component
the brief calls out by name. Reversed.

| Finding | Fix |
|---|---|
| Key Vault (brief requirement, not in original council scope) | `api/shared/keyvault.py` fetches `cosmos-key`, `language-key`, `admin-api-key` from Key Vault via a Service Principal (`ClientSecretCredential`) when `KEY_VAULT_URL` is set; merged into settings before `Settings()` is built. Fully optional — unset `KEY_VAULT_URL` and the app behaves exactly as before (app settings only). `/api/health` reports `secretsSource` (`"key-vault"` vs `"app-settings"`) so the integration is demonstrable, not just present. **Residual limitation, stated honestly:** the managed-identity obstacle the council found is still real on SWA Free — this doesn't eliminate every secret from app settings, the Service Principal's own `AZURE_CLIENT_SECRET` still has to live in one. What moves into Key Vault is the actual sensitive *data* (Cosmos/Language/admin keys), and the integration is real and live, not a vault that sits there unused. |
| M4 — `/api/health` public reconnaissance surface | Anonymous callers now get `{"status": "ok", "time": ...}` only; the full diagnostic payload (storage mode, classifier chain, AI config, `secretsSource`, ticket stats, warnings) requires the same `request_is_authenticated` check already used for `GET /api/tickets`. |

## Deferred items (accepted risk for free tier) — DO NOT wire without a paid/standalone host

These are intentionally *not* implemented on Azure Static Web Apps Free:

1. ~~**Managed identity for Cosmos/AI credentials**~~ — still true that SWA Free
   exposes no usable Function managed identity; superseded by the Round 2 Service
   Principal approach above, which gets Key Vault working without it.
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
retire the Service Principal in favour of Key Vault references via managed identity →
add GDPR delete/retention → add audit identity → add budget alerts. The in-app
throttle, honeypot, and the Key Vault secret store itself remain useful regardless
of host — only the *credential* used to reach Key Vault changes.
