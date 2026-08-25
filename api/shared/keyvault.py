"""
Azure Key Vault secret loading.

SWA Free's managed Functions expose no usable system-assigned managed
identity, so this authenticates with a Service Principal (an Azure AD App
Registration) instead. The three sensitive values (Cosmos key, Language key,
admin key) live in Key Vault; only the Service Principal's own credential
stays in an app setting.

Entirely optional: with KEY_VAULT_URL unset this module is a no-op and every
value keeps coming from app settings / environment variables, exactly as
before. A failure fetching any one secret is logged and skipped rather than
raised, so a bad Key Vault configuration degrades to app-settings values
instead of breaking the app -- same fail-soft philosophy as the rest of the
config layer.
"""

from __future__ import annotations

import logging
import os
import threading
from typing import Dict, Optional

log = logging.getLogger("tickettriage.keyvault")

# Key Vault secret name -> environment variable it overrides.
_SECRET_NAMES: Dict[str, str] = {
    "cosmos-key": "COSMOS_KEY",
    "language-key": "LANGUAGE_KEY",
    "admin-api-key": "ADMIN_API_KEY",
}

_cache: Optional[Dict[str, str]] = None
_cache_lock = threading.Lock()


def _clean(value: Optional[str]) -> str:
    return (value or "").strip()


def _fetch_from_key_vault() -> Dict[str, str]:
    vault_url = _clean(os.environ.get("KEY_VAULT_URL"))
    if not vault_url:
        return {}

    tenant_id = _clean(os.environ.get("AZURE_TENANT_ID"))
    client_id = _clean(os.environ.get("AZURE_CLIENT_ID"))
    client_secret = _clean(os.environ.get("AZURE_CLIENT_SECRET"))
    if not (tenant_id and client_id and client_secret):
        log.warning("KEY_VAULT_URL is set but AZURE_TENANT_ID/AZURE_CLIENT_ID/"
                    "AZURE_CLIENT_SECRET are not all present; skipping Key Vault.")
        return {}

    try:
        from azure.identity import ClientSecretCredential
        from azure.keyvault.secrets import SecretClient
    except ImportError:
        log.warning("azure-identity / azure-keyvault-secrets not installed; skipping Key Vault.")
        return {}

    try:
        credential = ClientSecretCredential(tenant_id, client_id, client_secret)
        client = SecretClient(vault_url=vault_url, credential=credential)
    except Exception:  # noqa: BLE001
        log.warning("Could not build a Key Vault client.", exc_info=True)
        return {}

    resolved: Dict[str, str] = {}
    for secret_name, env_name in _SECRET_NAMES.items():
        try:
            secret = client.get_secret(secret_name)
            value = _clean(getattr(secret, "value", None))
            if value:
                resolved[env_name] = value
        except Exception:  # noqa: BLE001
            log.warning("Could not fetch secret '%s' from Key Vault.", secret_name, exc_info=True)
    return resolved


def load_secrets_from_key_vault(refresh: bool = False) -> Dict[str, str]:
    """
    Fetch configured secrets from Key Vault, cached once per process.

    Returns a mapping of environment-variable name to value for whichever
    secrets were actually resolved. Callers merge this into os.environ before
    building Settings; an empty dict means "use app settings as normal."
    """
    global _cache
    with _cache_lock:
        if _cache is None or refresh:
            _cache = _fetch_from_key_vault()
        return dict(_cache)


def apply_key_vault_overrides(refresh: bool = False) -> bool:
    """Merge any Key Vault secrets into os.environ. Returns True if any were applied."""
    resolved = load_secrets_from_key_vault(refresh=refresh)
    for env_name, value in resolved.items():
        os.environ[env_name] = value
    return bool(resolved)
