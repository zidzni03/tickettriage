# COUNCIL VERDICT — TicketTriage security (2026-08-13)

Method: 14 parallel research agents (per-topic, code-grounded) → consolidated digest →
5-persona council (contrarian / first-principles / expansionist / outsider / executor),
run as parallel subprocesses → blank-context chairman synthesis.

## Verdict: BOUNDED PROCEED (adjudicated 3–2 split)

Proceed on the cheap, real, free-tier-viable criticals now; document the
identity/GDPR/infrastructure-heavy items as accepted risk. Do NOT build the auth-heavy
/ managed-identity / Key Vault / WAF plan — much of it is dead-on-arrival on SWA Free.

## Recommended fix order (DO now)
1. H2 — fail-closed admin: default ALLOW_ANONYMOUS_ADMIN=False; require_admin rejects when key unset; compare_digest.
2. H1 — gate GET /api/tickets* + /api/tickets/{id} behind auth; strip email/description from anonymous list; drop the email enumeration oracle.
3. H6 — fix api_location in the deploy workflow (currently empty → /api not deployed; H1/H2 are dead code until this lands).
4. H5-lite — in-memory per-IP fixed-window throttle on POST + body-size/page cap + honeypot; short-circuit the AI call when throttled.
5. One-liners — stop echoing exceptions in 500 bodies; trim /api/health detail; validate UUID route id; disable unused PUT; cap query substring length.
6. CI hardening — pin actions to commit SHAs; add permissions: block; Dependabot + CodeQL + secret scanning; restrict fork-PR secret access.
7. Headers — add CSP + HSTS + Permissions-Policy.

## DEFER (document, migration ADR, do later)
- Managed identity for Cosmos/AI + Key Vault references — requires a standalone
  Consumption Functions app (SWA Free exposes no usable Function MI) or SWA Standard.
- GDPR: erasure/delete endpoint, retention TTL, consent checkbox, AI-subprocessor residency note.
- Audit trail with identity/IP.
- Budget/cost metric alerts + 429-aware fallback signalling.

## DON'T (paid tier / not feasible on free)
- SWA-Function managed identity, private endpoints/network isolation, Front Door/WAF rate limiting (use in-app throttle + free CAPTCHA e.g. Turnstile).

## Next step
Single atomic commit: flip ALLOW_ANONYMOUS_ADMIN to False, auth-gate the ticket read routes, fix api_location in the workflow.

Full research + persona transcripts: .security-research/ (14 topics) and .security-council/ (5 personas + chairman).
