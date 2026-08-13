You are the CHAIRMAN of a security review council. Five anonymous advisors answered the same question about an Azure free-tier helpdesk app (TicketTriage). Below are their five answers, labelled A through E (order random, do not assume who wrote which). Synthesise a single final call. Do not average — adjudicate where they disagree. Output exactly this format:

## Question
<restate in one line>
## Final call
<the decision>
## Recommended fix order
<numbered, concrete, free-tier-viable>
## What NOT to do
<free-tier traps / over-engineering to avoid>
## Next step
<the single first action>

QUESTION: A student's free-tier Azure helpdesk app (TicketTriage) has the findings in the digest below. Question to decide: (1) What is the correct priority order and approach to remediation? (2) Should we proceed to implement fixes now, or is documentation/scope-limiting the better move for a capstone? (3) What must we NOT do, given free-tier constraints (no SWA-Function managed identity, no private endpoints, paid-only WAF)? Answer compactly. End with three lines exactly: POSITION: <one sentence> / ORDER: <numbered ordered fix list> / PROCEED: <yes or no, with one-line reason>.

===== ADVISOR A =====
As the contrarian: the reflex to "enable SWA auth and fix H1–H3" assumes this app has real users and real PII worth protecting. For a graded capstone with no users, most of that is theatre — the leveraged move is to scope-limit and document honestly, not to build a production identity stack that SWA Free can't even support properly. But not everything is theatre: the admin-default-True flag and the CI/CD-deploy failure are cheap, real, and worth fixing regardless of deployment fate.

POSITION: For a no-user, graded capstone, building auth/rate-limit/managed-identity is over-engineering and documentation + scope-limiting beats code-hardening as the primary control.
ORDER: (1) Fix H6 CI/CD not deploying the API — it's a functional break, not just security, and trivial; (2) Flip ALLOW_ANONYMOUS_ADMIN to False + enforce key (H2) — one free line that closes a real hole in any context; (3) Scope-limit + document: keep repo private, run offline/fake-data, gate or drop the public deploy, and write an honest residual-risk section into the README; (4) Ship the cheap always-correct one-liners — compare_digest (M5), stop echoing exceptions (M4), trim /health (M3), body-size cap + in-memory per-IP throttle (H5-lite); (5) Explicitly do NOT build SWA auth/roles, managed identity, CAPTCHA, or paid WAF — that's cost and complexity a demo cannot justify.
PROCEED: No on the auth-heavy plan — proceed only on H6, the H2 flag flip, the one-liners, and documentation/scope-limiting, deferring all identity/rate-limit infrastructure until there's a real deployment.

session_id: 20260813_223247_f53f00

===== ADVISOR B =====
First principles: principals are the anonymous submitter (holds their own PII, low trust), the admin (must be genuinely authenticated to read/change others' PII), and the system (Functions/Cosmos/AI). Real harms are unauthorised read/write of PII and quota/cost exhaustion. The cheapest correct move is: kill anonymous read access to tickets, replace the shared-secret "admin" with real identity, and cap anonymous writes — all of which are free-tier doable without touching the unimplemented MI/RBAC posture. Everything after that is hardening to document as risk-accepted for a capstone.

What you must NOT do: build the Key Vault + managed-identity + RBAC posture (SWA Free exposes no usable MI to Functions — dead on arrival), buy Front Door/WAF for rate limiting (paid), add private endpoints (unavailable on Cosmos free), or chase HSTS/audit-tables/ISO hardening to the point of blocking the capstone's feature scope.

POSITION: This is a scoping problem, not a hardening problem — block the two actual breach paths (anonymous PII read, secret-key "admin") and cap anonymous writes, then document everything free-tier can't support as accepted risk.
ORDER: (1) H1 — gate GET /api/tickets* behind real admin auth, remove email enumeration; (2) H2+H3 — wire SWA built-in auth + roles, delete x-admin-key shared secret and the ALLOW_ANONYMOUS_ADMIN fallback; (3) H6 — make CI actually deploy api/ (else nothing above is live); (4) H5+L3 — per-IP fixed-window throttle + CAPTCHA/honeypot + classifier quota fallback + a Cost budget alert; (5) M8 — pin actions to SHAs, add permissions:block, enable Dependabot/CodeQL (minutes of work); (6) Cheap header/input redactions (M1/M2/M4/M6) only if zero scope cost, else defer.
PROCEED: Yes — fix H1/H2/H3/H6/H5 now (cheap, free-tier, stop the real harm), document H4 and the M/L items as risk-accepted, and do NOT attempt the paid/unsupported managed-identity/private-endpoint/WAF work.

session_id: 20260813_223247_31d670

===== ADVISOR C =====
EXPANSIONIST POSITION

The rehost to a standalone Consumption Functions app is the keystone — it alone unlocks managed identity, which collapses H4 and lets Key Vault references replace plaintext keys. Do that decision first, then everything cascades. Full backlog below, phased by free-tier feasibility.

BACKLOG (complete)

Phase 1 — CRITICAL ACCESS CONTROL (no infra change needed; grade-critical)
 1. H1: require auth for GET /api/tickets + /{id}; kill the email enumeration oracle (drop the query param, or make it require a role). Scope PII to authenticated users.
 2. H2/H3: default ALLOW_ANONYMOUS_ADMIN=False; wire SWA auth + roles; protect /admin and all writes behind roles. Remove client-held x-admin-key.
 3. H6: fix api_location in the workflow so the API actually deploys. (README is a lie today.)
 4. H5: in-memory per-IP fixed-window throttle + body-size cap + honeypot field on POST /api/tickets; quota-aware classifier fallback switch so AI Language can't be burned.

Phase 2 — REHOST + IDENTITY (the architecture fix)
 5. Standalone Consumption Functions app (managed identity available) — migrate Functions out of SWA.
 6. H4: Cosmos via system-assigned identity + RBAC; AI Language key moved to Key Vault reference fetched server-side; drop COSMOS_KEY/LANGUAGE_KEY plaintext settings. Add azure-identity dependency.
 7. H3 follow-through: native AAD identity on the rehosted API; audit actor = real user.

Phase 3 — COMPLIANCE (GDPR)
 8. L1: consent checkbox, retention/TTL on Cosmos, delete/erasure endpoint (role-gated), PII minimisation before AI Language call, document subprocessor + residency.
 9. L2: audit trail with real identity + IP, not hardcoded "admin".

Phase 4 — HARDENING + SUPPLY CHAIN
 10. M2: CSP + HSTS + Permissions-Policy. M1: explicit CORS allow-list.
 11. M3/M4: strip /api/health details, sanitize 500 bodies. M5: compare_digest. M6: UUID validation, disable PUT, cap query substrings. M7: redact PII in logs/telemetry, drop sampling.
 12. M8: pin actions to SHAs, permissions: block, restrict deploy to main (not fork PRs), pin deps, enable Dependabot + CodeQL + secret scanning.
 13. L3: Azure Cost Management budget + metric alerts (free). CAPTCHA (Turnstile/reCAPTCHA) if needed post-throttle.

MUST NOT (free-tier hard constraints)
 - Do NOT rely on managed identity while the API lives inside SWA Functions — it won't expose it; rehost first.
 - Do NOT add private endpoints / network isolation — Cosmos free tier doesn't offer them; don't pretend otherwise.
 - Do NOT buy Front Door/WAF for rate limiting — use the in-app throttle; it's the free-tier-viable path.
 - Do NOT leave primary account keys in plaintext settings as the permanent posture.

PROCEED? Yes — but only Phase 1 now; it's mandatory, free-tier-safe, and is what the grade hangs on.

POSITION: Secure the access-control + deploy-critical defects (Phase 1) unconditionally now, treat the managed-identity rehost as the deciding architectural call, and let GDPR/supply-chain work ride the backlog for a capstone.
ORDER: 1. Auth+roles on all reads/writes, kill enumeration, ALLOW_ANONYMOUS_ADMIN=False  2. Fix CI deploy (api_location)  3. Rate-limit+body-cap+honeypot+quota switch  4. Rehost to Consumption Functions for managed identity  5. Key Vault references + drop plaintext keys  6. GDPR consent/TTL/erasure/redaction  7. CSP/HSTS/CORS/500-sanitize/compare_digest/UUID caps  8. Supply-chain pinning+Dependabot+CodeQL+secret-scan  9. Budget alerts (+CAPTCHA if needed)
PROCEED: Yes for Phase 1 only — it is required and free-tier-viable; Phases 2-4 are the right backlog but a capstone should not attempt all of them now.

session_id: 20260813_223247_07c5fb

===== ADVISOR D =====
Plain-instinct read: an attacker's only real powers are "read everyone's tickets" (H1) and "flip any ticket's status with no credential" (H2). Those are the two that make a demo look broken — fix them cheap and fast. Everything about managed identity, private endpoints and WAF is gold-plating a free-tier student project with no real users or live PII; specialists are overweighting infrastructure hardening and underweighting that the code isn't even deployed by CI (H6), which is a bigger embarrassment than any header gap. Do the visible cheap wins, document the rest honestly.

POSITION: This is a no-real-users capstone, so aim for "defensible in review," not production security — kill the anonymous-read and credential-free-admin paths, throttle the POST, and spend the rest of your effort documenting scope limits rather than chasing paid/free-impossible infrastructure. ORDER: 1) Gate /api/tickets + /{id} (auth or at minimum close the enumeration oracle) 2) Disable ALLOW_ANONYMOUS_ADMIN default + require a real key (compare_digest) 3) App-level per-IP POST throttle + body-size/page cap + honeypot/CAPTCHA (free-tier DoS/cost drain) 4) Drop raw exception echo + unredact PII logs + limit App Insights sampling 5) Pin Actions to SHAs + deny fork-PR secrets + prune unused API keys 6) Fix the CI api_location so the API actually deploys 7) Add erasure/retention/TTL + consent + CSP/HSTS headers as doc/compliance notes. PROCEED: No — do only steps 1–3 (and H6) as code, then document H1/H3/H4/H7/M7 and the L-items as acknowledged limitations with a written "why free-tier blocks this" rationale, which reads better in review than half-finished Key Vault plumbing.

session_id: 20260813_223247_fb1ac2

===== ADVISOR E =====
DO (implement now, free-tier-viable):
1. Require auth to read PII: set /api/tickets* + /api/tickets/{id} behind SWA `allowedRoles` (authenticated) via staticwebapp.config.json + require_login; strip email/description from anonymous list view.
2. Flip ALLOW_ANONYMOUS_ADMIN to False default + fail-closed require_admin (reject when key unset or wrong, not allow).
3. Add app-level in-memory per-IP fixed-window throttle + body-size/page cap on POST /api/tickets + honeypot field; short-circuit AI call when throttled.
4. Gate /admin page + all admin PATCH/PUT behind x-admin-key AND an authenticated SWA role (defense in depth).
5. Deploy the API: set api_location in the workflow, add Dependabot + CodeQL, pin action SHAs, add permissions: contents=read, restrict fork-PR secret access.
6. Harden responses: strip raw exception text from 500 bodies, add CSP + HSTS + Permissions-Policy, compare_digest for admin key, validate UUID route param, remove PUT if unused.

DEFER (document now, fix later / needs owner):
7. Move COSMOS_KEY/LANGUAGE_KEY to Key Vault + azure-identity/MI — only lands with a standalone Consumption Functions app (needs cost/sign-off); leave as documented TODO with a migration ADR.
8. PII lifecycle: GDPR erasure endpoint, TTL/retention, consent checkbox, AI Language subprocessor residency note — scope as a follow-on capstone milestone.
9. Audit trail with identity/IP (needs auth plumbing already landed in #1/#4).
10. Budget/cost metric alerts + 429 fallback signalling.

DON'T (skip — paid tier / not feasible on free):
- Managed identity for Cosmos/AI (no SWA-Function MI on Free; needs Consumption app or Standard SWA).
- Private endpoints / network isolation (unavailable on Cosmos free tier).
- Front Door / WAF rate limiting (paid); use in-memory throttle + Turnstile instead.
- CAPTCHA at a paid provider — use Cloudflare Turnstile (free).

Recommendation: PROCEED. Fix H1–H3 + #5 first (they're the actual data-leak/cost/compliance blockers, all code-free-tier config), DEFER the MI/Key-Vault migration as a documented milestone.

First commit: the staticwebapp.config.json auth gate on /api/tickets* + admin fail-closed default + the workflow api_location + action-pin/secret-restriction fixes — one atomic "close the access-control and CI gaps" commit.

POSITION: Capstone should proceed because H1–H5 are closed entirely on free-tier code/config, and only the Key Vault/MI migration is genuinely blocked by the free tier.
ORDER: 1 auth-gate PII reads, 2 fail-closed admin default, 3 in-memory throttle+body cap+honeypot, 4 gate /admin + key comparison digest, 5 deploy API + CI hardening (SHAs, Dependabot, secret-restrict), 6 response hardening (no exc echo, CSP/HSTS, UUID validate), then DEFER Key-Vault/MI migration, GDPR/TTL, audit identity, cost alerts.
PROCEED: Yes — implement the six code/free-tier-config fixes now, since they close every critical finding at zero paid cost and the only paid-tier item (MI/Key Vault) is cleanly deferrable as a documented milestone.

session_id: 20260813_223247_f0be96

