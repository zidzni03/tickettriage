#!/usr/bin/env bash
# TicketTriage security research — spawn N parallel research agents via `hermes chat`.
set -u
HERMES="$(which hermes)"
OUT="D:/Projects/Microsoft FSD/tickettriage/.security-research"
mkdir -p "$OUT"
cd "$OUT" || exit 1

COMMON='You are a focused application-security researcher. The target is TicketTriage, a free-tier Azure helpdesk SPA (capstone). Stack: Azure Static Web Apps (Free) + Azure Functions Python v2 (function_app.py) + Cosmos DB NoSQL (free tier, partition key /id) + Azure AI Language (F0) + Key Vault managed identity + GitHub Actions CI/CD. The full source is cloned at D:/Projects/Microsoft FSD/tickettriage — read the actual files (frontend/, api/, .github/workflows/, staticwebapp.config.json) and ground every claim in real code with file/line evidence. Output ONLY: a compact findings list, each item = Severity | Issue | Evidence(file:line) | Concrete fix. No preamble, no headers, no fluff. Max 12 findings.'

cat > "01-swa-auth.md" <<EOF
$COMMON
Research topic: Azure Static Web Apps authentication and authorization. Focus on: the allowedRoles setting in staticwebapp.config.json, the x-ms-client-principal header, SWA built-in auth vs a client-supplied shared secret (this app uses an x-admin-key header typed into the browser), and how to correctly lock /api routes so POST /api/tickets stays anonymous but GET/PATCH of tickets is admin-only. Identify the current gaps in this repo.
EOF

cat > "02-cosmos-security.md" <<EOF
$COMMON
Research topic: Azure Cosmos DB NoSQL security. Focus on: primary-key credential (cosmos_key) vs Azure AD managed identity for the data plane, RBAC data roles, network isolation/private endpoints on free tier, partition key design (/id) abuse vectors, and SQL injection via query parameters (the repo uses parameterised @-params — verify and note any residual risk). Recommend the least-privilege config for a free-tier capstone.
EOF

cat > "03-functions-security.md" <<EOF
$COMMON
Research topic: Azure Functions (Python v2) security. Focus on: function-level auth, input validation and size limits, rate limiting / throttling on the Consumption (free) plan, returning raw exception text to clients (the repo echoes exc in 500 responses), and route param handling. Point to the exact files in api/.
EOF

cat > "04-ai-language-security.md" <<EOF
$COMMON
Research topic: Azure AI Language service security and abuse. Focus on: subscription key handling (LANGUAGE_KEY passed per request), request payload size limits, text/prompt-injection into the classifier, and free-tier (F0) cost/quota exhaustion via anonymous submissions. Note where the repo sends user text to the service (api/shared/classifier.py).
EOF

cat > "05-keyvault-identity.md" <<EOF
$COMMON
Research topic: Azure Key Vault and managed identity. Focus on: Key Vault App Setting references (@Microsoft.KeyVault(...)) in Azure Functions, system-assigned managed identity with the Key Vault Secrets User RBAC role, least-privilege RBAC, and whether the repo config.py is correctly wired for this (it reads COSMOS_KEY/LANGUAGE_KEY from env). Identify any gap between the documented posture and the code.
EOF

cat > "06-owasp-top10.md" <<EOF
$COMMON
Research topic: OWASP Top 10 (2021 and 2025 draft) applied to a serverless ticket system. Focus on: broken access control / IDOR (GET /api/tickets/{id} has no ownership check), injection, security misconfiguration, and cryptographic failures. Map each relevant OWASP item to concrete evidence in this repo.
EOF

cat > "07-ratelimiting-dos.md" <<EOF
$COMMON
Research topic: Rate limiting and denial-of-service / cost-exhaustion on Azure free-tier. The app is fully free tier (SWA Free, Functions Consumption, Cosmos free, AI F0) and POST /api/tickets is anonymous and unthrottled. Detail realistic abuse scenarios (RU exhaustion, AI quota exhaustion, storage flooding) and concrete mitigations that work on the free tier (IP throttling, CAPTCHA, honeypot, budget alerts, Azure Front Door/WAF limits).
EOF

cat > "08-pii-gdpr.md" <<EOF
$COMMON
Research topic: PII and data protection / GDPR for a ticket system that stores submitter name + email + free-text description in Cosmos DB. Focus on: encryption at rest and in transit, data retention and deletion (right to erasure), minimisation, logging PII, and lawful basis. Identify what the repo currently does and what is missing for a compliant capstone.
EOF

cat > "09-headers-cors.md" <<EOF
$COMMON
Research topic: Web security headers and CORS for an Azure Static Web App + Azure Functions API. The repo sets X-Content-Type-Options, X-Frame-Options, Referrer-Policy in staticwebapp.config.json but no CSP and no HSTS. Specify the exact recommended header block (CSP, HSTS, Permissions-Policy) and CORS guidance for SWA managed functions vs a standalone Functions app.
EOF

cat > "10-xss-dom.md" <<EOF
$COMMON
Research topic: XSS and DOM injection in a vanilla-JS SPA. The repo uses an esc() helper and innerHTML in admin.js/submit.js. Assess the escaping approach, identify any sink where unescaped data reaches innerHTML or eval/attribute contexts (e.g. style width, CSS.escape, aria-label), and recommend hardening (CSP, DOMPurify, textContent).
EOF

cat > "11-cicd-supplychain.md" <<EOF
$COMMON
Research topic: CI/CD and supply-chain security. Focus on: the GitHub Actions workflow (Azure/static-web-apps-deploy@v1, repo_token, an AZURE_STATIC_WEB_APPS_API_TOKEN secret), whether OIDC federated credentials vs long-lived secrets should be used, pinned actions vs tags, dependency pinning in requirements.txt (currently uses >=), and secret scanning / push protection.
EOF

cat > "12-appinsights-logging.md" <<EOF
$COMMON
Research topic: Azure Application Insights and logging security. The app enables Application Insights in host.json. Assess telemetry data exposure, accidental PII in logs (ticket descriptions are logged via log.exception), sampling, and how to redact/scrub PII. Point to host.json and any logging calls.
EOF

cat > "13-attack-surface.md" <<EOF
$COMMON
Research topic: Attack-surface enumeration and a penetration-test checklist for this specific app. Enumerate every reachable endpoint (from function.json + frontend/js/api.js), the auth state of each, and produce an ordered pentest checklist a student can execute against the deployed site. Be concrete to this repo routes.
EOF

cat > "14-wellarchitected.md" <<EOF
$COMMON
Research topic: Azure Well-Architected Framework Security pillar + compliance mapping for a free-tier capstone. Map the repo current state to the Security pillar checklist and note which NIST/ISO 27001 controls are demonstrated vs missing. Keep it practical and tied to this app.
EOF

# Launch all research agents in parallel.
for f in "$OUT"/*.md; do
  name="$(basename "$f" .md)"
  "$HERMES" chat -q "$(cat "$f")" -m deepseek-v4-flash --provider opencode-go -Q \
    > "$OUT/$name.out.txt" 2>&1 &
done
wait
echo "RESEARCH DONE"
