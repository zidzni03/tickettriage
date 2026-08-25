"""
Static checks for the security-hardening Definition of done.

These read config/CI files directly so that a regression in the auth gate,
headers, workflow pinning, dependency pinning, or 500-response handling fails
the test suite.
"""

import glob
import json
import re
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _route(route: str, methods):
    cfg = json.loads(read("frontend/staticwebapp.config.json"))
    for entry in cfg["routes"]:
        if entry.get("route") == route and entry.get("methods") == methods:
            return entry
    return None


def test_staticwebapp_has_security_headers():
    headers = json.loads(read("frontend/staticwebapp.config.json"))["globalHeaders"]
    assert "Content-Security-Policy" in headers
    assert "Strict-Transport-Security" in headers
    assert "Permissions-Policy" in headers


def test_staticwebapp_admin_and_ticket_read_routes_are_gated():
    routes = json.loads(read("frontend/staticwebapp.config.json"))["routes"]

    post = _route("/api/tickets", ["POST"])
    assert post is not None and "anonymous" in post["allowedRoles"]

    list_get = _route("/api/tickets", ["GET"])
    assert list_get is not None
    assert {"admin", "authenticated"} & set(list_get["allowedRoles"])
    assert "anonymous" not in list_get["allowedRoles"]

    item_get = _route("/api/tickets/*", ["GET"])
    assert item_get is not None
    assert {"admin", "authenticated"} & set(item_get["allowedRoles"])
    assert "anonymous" not in item_get["allowedRoles"]

    admin = next((r for r in routes if r.get("route") == "/admin"), None)
    assert admin is not None
    assert {"admin", "authenticated"} & set(admin["allowedRoles"])


def test_swa_workflow_api_location_and_pinned_actions():
    wf = read(".github/workflows/azure-static-web-apps-gentle-mud-038b99510.yml")
    assert 'api_location: "api"' in wf
    # Deploy jobs must not run for fork PRs (secret exfiltration guard).
    assert "head.repo.full_name == github.repository" in wf
    assert "permissions:" in wf and "contents: read" in wf


def test_all_workflow_actions_pinned_to_commit_shas():
    sha = re.compile(r"@[0-9a-f]{40}\b")
    tag = re.compile(r"@(v\d+|main|master)\b")
    for workflow in glob.glob(str(ROOT / ".github" / "workflows" / "*.yml")):
        for line in read(workflow).splitlines():
            stripped = line.strip()
            if stripped.startswith("uses:"):
                assert sha.search(stripped), f"action not pinned to a SHA: {stripped}"
                assert not tag.search(stripped), f"action pinned to a mutable tag: {stripped}"


def test_requirements_are_exactly_pinned():
    for line in read("api/requirements.txt").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and not line.startswith("-"):
            assert "==" in line, f"unpinned requirement: {line}"
    # Azure Functions 2.x requires Python 3.13; this app runs on python:3.11.
    assert "azure-functions==1.25.0" in read("api/requirements.txt")


def test_no_exception_interpolation_in_500_responses():
    for path in ["api/tickets/__init__.py", "api/ticket_item/__init__.py"]:
        assert "{exc}" not in read(path), f"{path} still interpolates exception text"


def test_allow_anonymous_admin_defaults_to_false():
    src = read("api/shared/config.py")
    assert 'ALLOW_ANONYMOUS_ADMIN"), default=False)' in src
    assert 'ALLOW_ANONYMOUS_ADMIN"), default=True)' not in src


def test_adr_documents_deferred_items():
    adr = read("docs/ADR-security-remediation.md")
    for keyword in ["Managed identity", "Key Vault", "GDPR", "Audit", "budget"]:
        assert keyword in adr, f"ADR missing deferred item: {keyword}"
