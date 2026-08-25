from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 1600
BG = (13, 17, 23)          # github dark
PANEL = (22, 27, 34)
BORDER = (48, 54, 61)
TXT = (230, 237, 243)
MUTED = (139, 148, 158)
MONO = (121, 192, 255)     # file paths
ACCENT = (88, 166, 255)

MONO_F = r"C:\Windows\Fonts\consola.ttf"
SANS_F = r"C:\Windows\Fonts\segoeui.ttf"

def font(p, bold=False):
    try:
        return ImageFont.truetype(SANS_F, p)
    except Exception:
        return ImageFont.load_default()

def mono(p):
    try:
        return ImageFont.truetype(MONO_F, p)
    except Exception:
        return ImageFont.load_default()

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

sections = [
    ("API / BACKEND  (Python)", (86, 211, 100), [
        ("api/shared/config.py:53",        "Admin fail-closed — ALLOW_ANONYMOUS_ADMIN default False"),
        ("api/shared/http.py:57",          "Constant-time key compare — hmac.compare_digest"),
        ("api/shared/http.py:69",          "require_admin fail-closed (401 when key unset)"),
        ("api/shared/http.py:40-44",       "Request body size cap (413 when too large)"),
        ("api/shared/http.py:149",         "Rate limit — per-IP fixed window on POST"),
        ("api/shared/http.py:157",         "Honeypot field check on submit"),
        ("api/shared/models.py:195-200",   "PII redaction — redacted_view strips name/email/desc"),
        ("api/shared/models.py:36-42",     "Monotonic utc_now_iso (distinct timestamps)"),
        ("api/tickets/__init__.py:46,56",  "Drop email-enumeration + redact PII on list"),
        ("api/tickets/__init__.py:60,69",  "Apply rate limit + honeypot to POST"),
        ("api/ticket_item/__init__.py:30", "UUID id validation before store lookup"),
        ("api/ticket_item/__init__.py:62", "Generic 500 (no exception text leaked)"),
        ("api/ticket_item/function.json",  "Removed unused PUT method"),
    ]),
    ("FRONTEND / CONFIG", (210, 168, 255), [
        ("frontend/staticwebapp.config.json", "GET /api/tickets* → admin/authenticated; POST → anonymous"),
        ("frontend/staticwebapp.config.json", "/admin route protected (allowedRoles)"),
        ("frontend/staticwebapp.config.json", "CSP + HSTS + Permissions-Policy headers"),
        ("frontend/index.html + css + submit.js", "Honeypot field added to the form"),
    ]),
    ("CI/CD & SUPPLY CHAIN", (255, 166, 87), [
        (".github/workflows/*.yml:40",     "api_location:\"api\" — API now actually deploys"),
        (".github/workflows/*.yml:26",     "Actions pinned to full commit SHAs"),
        (".github/workflows/*.yml:12,23",  "permissions: contents read (least privilege)"),
        (".github/workflows/*.yml:17",     "Fork-PR deploy guard"),
        (".github/workflows/codeql.yml",   "CodeQL security-and-quality scan (new)"),
        (".github/dependabot.yml",         "Dependabot: github-actions + pip (new)"),
        ("api/requirements.txt",           "Dependencies pinned to exact versions (=="),
    ]),
    ("DOCUMENTATION", (255, 123, 114), [
        ("docs/ADR-security-remediation.md", "Deferred items: MI rehost, Key Vault, GDPR, audit"),
        ("SECURITY_REVIEW.md",               "Original H/M/L findings (code-grounded)"),
        ("COUNCIL_VERDICT.md",               "5-persona council decision + fix order"),
    ]),
    ("TESTS", (255, 213, 128), [
        ("tests/test_security_config.py", "Security regression tests (new, 99 lines)"),
        ("tests/test_api.py",             "Updated for auth gate + rate limit + redaction"),
    ]),
]

# Title
d.text((40, 30), "TicketTriage — Security Changes: Location Map", font=font(34), fill=TXT)
d.text((40, 74), "Every fix with its exact file and line. 108/108 tests pass.", font=font(18), fill=MUTED)

y = 120
for title, color, rows in sections:
    # section header bar
    d.rectangle([40, y, W-40, y+40], fill=PANEL, outline=BORDER)
    d.rectangle([40, y, 48, y+40], fill=color)
    d.text((58, y+8), title, font=font(20), fill=TXT)
    y += 52
    for fpath, desc in rows:
        d.rectangle([40, y, W-40, y+34], fill=(16, 20, 26), outline=BORDER)
        d.text((58, y+7), fpath, font=mono(17), fill=MONO)
        # description to the right of the file path
        fw = d.textlength(fpath, font=mono(17))
        d.text((58 + fw + 24, y+7), desc, font=font(17), fill=TXT)
        y += 40
    y += 8

img = img.crop((0, 0, W, y + 20))
img.save(r"D:\Projects\Microsoft FSD\tickettriage\security-locations.png")
print("saved", img.size)
