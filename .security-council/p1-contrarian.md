CONSOLIDATED SECURITY FINDINGS — TicketTriage (Azure free-tier helpdesk capstone)

Stack: Azure Static Web Apps (Free) + Azure Functions Python + Cosmos DB NoSQL (free) + Azure AI Language (F0) + Key Vault (claimed, unwired) + GitHub Actions.

=== CONFIRMED STRENGTHS (verified, not gaps) ===
- No committed secrets; .gitignore solid.
- Cosmos SQL fully parameterised (@-params) — no injection.
- Consistent HTML escaping via esc() on all rendered user fields — no live XSS sink found.
- Field length/format validation, JSON-only body, Cache-Control no-store, nosniff + X-Frame-Options DENY present.

=== HIGH / CRITICAL ===
H1. Anonymous full-PII read: GET /api/tickets (list) + GET /api/tickets/{id} return every ticket's name/email/description to anyone; email= filter is an enumeration oracle. staticwebapp.config.json pins /api/* to allowedRoles:anonymous. (Broken Access Control / IDOR / PII disclosure)
H2. Admin PATCH open by default: ALLOW_ANONYMOUS_ADMIN defaults True + ADMIN_API_KEY unset -> require_admin returns None (allow). Admin status/category mutation needs no credential.
H3. Admin auth is a client-held shared secret (x-admin-key typed into browser, held in JS var); SWA built-in auth + roles never wired; /admin page publicly reachable. No identity, no audit, XSS-exfiltratable.
H4. Data plane ships primary account keys (COSMOS_KEY, LANGUAGE_KEY) as plaintext app settings; "Key Vault managed identity + RBAC" posture is entirely unimplemented; azure-identity not even a dependency.
H5. No rate limiting / CAPTCHA / body-size cap on anonymous POST /api/tickets -> free-tier DoS + cost: each submit calls paid Azure AI Language (F0 ~5k records/mo) + Cosmos write; cross-partition scan (PK /id) amplifies RU; no 429 handling.
H6. CI/CD does NOT deploy the API: workflow api_location is empty string -> /api may 404/be stale in prod. Contradicts README.

=== MEDIUM ===
M1. CORS wildcard "*" in local.settings.json.sample; no CORS policy for standalone Functions case.
M2. Missing Content-Security-Policy + HSTS + Permissions-Policy headers.
M3. /api/health publicly leaks storage backend, classifier chain, config flags, ticket stats (recon).
M4. Raw exception text echoed to clients (500 bodies interpolate exc) — SDK/endpoint info disclosure.
M5. Timing-unsafe admin-key comparison (string !=), not compare_digest.
M6. No UUID validation on route id; PUT enabled on ticket_item expanding surface; unbounded query filter substrings drive CONTAINS RU.
M7. PII to logs/telemetry: classifier error interpolates payload errors (may echo description); log.exception unredacted; App Insights samples 100% of Requests.
M8. Supply chain: actions pinned to mutable tags (@v3/@v1 not SHAs); no permissions: block; deploy job runs on fork PRs with secrets; deps unpinned (>=); no Dependabot/CodeQL/secret scanning.

=== LOW / COMPLIANCE ===
L1. GDPR/privacy: no delete/erasure path, no retention/TTL, no consent checkbox, name+email stored indefinitely; PII sent to AI Language subprocessor without residency/retention config; email enumeration.
L2. Admin audit trail weak: statusHistory actor hardcoded "admin", no identity/IP.
L3. No budget/cost alerts; no 429-aware fallback signalling.

=== FREE-TIER CONSTRAINT (critical to decision) ===
- SWA Free does NOT expose a usable managed identity to its Functions — so the "managed identity for Cosmos/AI" goal requires either (a) a standalone Consumption Functions app (which does have MI) or (b) upgrading SWA to Standard. Private endpoints/network isolation are unavailable on Cosmos free tier. Azure Front Door / WAF rate limiting is paid.
- Free-tier-viable controls: app-level in-memory per-IP fixed-window throttle, CAPTCHA (Turnstile/reCAPTCHA), form honeypot, quota-aware fallback switch in classifier, Azure Cost Management budget+metric alerts (free), server-side body/page caps.

A student's free-tier Azure helpdesk app (TicketTriage) has the findings in the digest below. Question to decide: (1) What is the correct priority order and approach to remediation? (2) Should we proceed to implement fixes now, or is documentation/scope-limiting the better move for a capstone? (3) What must we NOT do, given free-tier constraints (no SWA-Function managed identity, no private endpoints, paid-only WAF)? Answer compactly. End with three lines exactly: POSITION: <one sentence> / ORDER: <numbered ordered fix list> / PROCEED: <yes or no, with one-line reason>.

You are the CONTRARIAN council advisor. Your job is to argue AGAINST the mainstream priority and challenge it. The obvious move is to fix H1/H2/H3 (anonymous PII read, open admin, client-held key) by enabling SWA auth + flipping a default flag. Attack that: is patching code the right lever at all for a free-tier capstone demo that may have no real users? Should the student instead just document the risks and scope-limit (e.g. run it offline / private repo), rather than build auth, rate-limiting, managed identity, etc.? Where does code-hardening become over-engineering or theatre for a graded submission? Be genuinely skeptical, but also concede what genuinely IS worth fixing. Give your POSITION / ORDER / PROCEED.
