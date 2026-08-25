#!/usr/bin/env bash
# TicketTriage — security council: 5 personas in parallel, then chairman synthesis.
set -u
HERMES="$(which hermes)"
DIR="D:/Projects/Microsoft FSD/tickettriage/.security-council"
cd "$DIR" || exit 1
DIGEST="$(cat digest.md)"

QUESTION="A student's free-tier Azure helpdesk app (TicketTriage) has the findings in the digest below. Question to decide: (1) What is the correct priority order and approach to remediation? (2) Should we proceed to implement fixes now, or is documentation/scope-limiting the better move for a capstone? (3) What must we NOT do, given free-tier constraints (no SWA-Function managed identity, no private endpoints, paid-only WAF)? Answer compactly. End with three lines exactly: POSITION: <one sentence> / ORDER: <numbered ordered fix list> / PROCEED: <yes or no, with one-line reason>."

# --- Persona 1: contrarian ---
cat > "p1-contrarian.md" <<EOF
$DIGEST

$QUESTION

You are the CONTRARIAN council advisor. Your job is to argue AGAINST the mainstream priority and challenge it. The obvious move is to fix H1/H2/H3 (anonymous PII read, open admin, client-held key) by enabling SWA auth + flipping a default flag. Attack that: is patching code the right lever at all for a free-tier capstone demo that may have no real users? Should the student instead just document the risks and scope-limit (e.g. run it offline / private repo), rather than build auth, rate-limiting, managed identity, etc.? Where does code-hardening become over-engineering or theatre for a graded submission? Be genuinely skeptical, but also concede what genuinely IS worth fixing. Give your POSITION / ORDER / PROCEED.
EOF

# --- Persona 2: first-principles ---
cat > "p2-firstprinciples.md" <<EOF
$DIGEST

$QUESTION

You are the FIRST-PRINCIPLES council advisor. Ignore tooling and frameworks. Derive the answer from fundamentals: who are the principals (anonymous submitter vs admin vs system), what data must be protected (PII), what is the cheapest correct move that stops the real harm (unauthorised read/write of PII, quota exhaustion), and what is the minimum viable security posture for this app. Do not pad. Give a crisp, minimal, correct fix order and a clear proceed decision. Give your POSITION / ORDER / PROCEED.
EOF

# --- Persona 3: expansionist ---
cat > "p3-expansionist.md" <<EOF
$DIGEST

$QUESTION

You are the EXPANSIONIST council advisor. You want the app genuinely, thoroughly secure and compliant, not just patched for a demo. Build the complete remediation backlog: enable SWA auth + roles, move Cosmos/AI to managed identity (note the free-tier rehost requirement), Key Vault references, rate limiting + CAPTCHA, GDPR erasure/retention/consent, supply-chain pinning + Dependabot + CodeQL + secret scanning, CSP/HSTS headers, audit trail, logging redaction, budget alerts. Prioritise it into a phased plan (what must happen now vs later vs nice-to-have), and state clearly whether the student should attempt all of it or a subset. Give your POSITION / ORDER / PROCEED.
EOF

# --- Persona 4: outsider ---
cat > "p4-outsider.md" <<EOF
$DIGEST

$QUESTION

You are the OUTSIDER council advisor — a sharp generalist with NO Azure-specific expertise and no attachment to this codebase. Look at the findings with fresh eyes: what is genuinely surprising or obviously wrong to a non-specialist, what would you intuitively fix first, and are there any risks the specialists are over- or under-weighting? Don't get lost in Azure service names — judge by plain security instinct (who can read/write what, can an attacker break or drain it). Give your POSITION / ORDER / PROCEED.
EOF

# --- Persona 5: executor ---
cat > "p5-executor.md" <<EOF
$DIGEST

$QUESTION

You are the EXECUTOR council advisor — a pragmatic operator who must actually implement whatever is decided, on a free-tier budget, quickly. Produce the exact ordered task list to implement NOW, respecting the free-tier constraints (app-level rate limiting only, no SWA-Function managed identity, no paid WAF, CAPTCHA via a free provider). Explicitly split into DO (implement now), DEFER (document, do later), and DON'T (skip / would require paid tier). Recommend proceed-or-not and what the very first commit should be. Give your POSITION / ORDER / PROCEED.
EOF

# Launch 5 personas in parallel.
for f in p1-contrarian p2-firstprinciples p3-expansionist p4-outsider p5-executor; do
  "$HERMES" chat -q "$(cat "$f.md")" -m deepseek-v4-flash --provider opencode-go -Q \
    > "$f.out.txt" 2>&1 &
done
wait
echo "PERSONAS DONE"

# --- Chairman synthesis (blank context: only the 5 answers + question) ---
{
  echo "You are the CHAIRMAN of a security review council. Five anonymous advisors answered the same question about an Azure free-tier helpdesk app (TicketTriage). Below are their five answers, labelled A through E (order random, do not assume who wrote which). Synthesise a single final call. Do not average — adjudicate where they disagree. Output exactly this format:"
  echo ""
  echo "## Question"
  echo "<restate in one line>"
  echo "## Final call"
  echo "<the decision>"
  echo "## Recommended fix order"
  echo "<numbered, concrete, free-tier-viable>"
  echo "## What NOT to do"
  echo "<free-tier traps / over-engineering to avoid>"
  echo "## Next step"
  echo "<the single first action>"
  echo ""
  echo "QUESTION: $QUESTION"
  echo ""
  echo "===== ADVISOR A ====="; cat p1-contrarian.out.txt; echo ""
  echo "===== ADVISOR B ====="; cat p2-firstprinciples.out.txt; echo ""
  echo "===== ADVISOR C ====="; cat p3-expansionist.out.txt; echo ""
  echo "===== ADVISOR D ====="; cat p4-outsider.out.txt; echo ""
  echo "===== ADVISOR E ====="; cat p5-executor.out.txt; echo ""
} > chairman.md

"$HERMES" chat -q "$(cat chairman.md)" -m deepseek-v4-flash --provider opencode-go -Q \
  > chairman.out.txt 2>&1
echo "COUNCIL DONE"
