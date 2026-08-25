"""
Key Vault secret loading. All azure-identity / azure-keyvault-secrets calls
are mocked -- no real Key Vault or Service Principal is ever touched.
"""

from unittest.mock import MagicMock, patch

from shared import keyvault
from shared.config import get_settings


def _reset_kv_cache():
    keyvault._cache = None


def test_noop_when_key_vault_url_unset(clean_env):
    _reset_kv_cache()
    assert keyvault.load_secrets_from_key_vault(refresh=True) == {}
    assert keyvault.apply_key_vault_overrides(refresh=True) is False

    settings = get_settings(refresh=True)
    assert settings.secrets_source == "app-settings"


def test_noop_when_credential_parts_are_missing(monkeypatch, clean_env):
    monkeypatch.setenv("KEY_VAULT_URL", "https://kv-tickettriage.vault.azure.net/")
    # AZURE_TENANT_ID / AZURE_CLIENT_ID / AZURE_CLIENT_SECRET left unset.
    _reset_kv_cache()
    assert keyvault.load_secrets_from_key_vault(refresh=True) == {}


def _secret(value):
    secret = MagicMock()
    secret.value = value
    return secret


def test_fetches_and_merges_secrets(monkeypatch, clean_env):
    monkeypatch.setenv("KEY_VAULT_URL", "https://kv-tickettriage.vault.azure.net/")
    monkeypatch.setenv("AZURE_TENANT_ID", "tenant-id")
    monkeypatch.setenv("AZURE_CLIENT_ID", "client-id")
    monkeypatch.setenv("AZURE_CLIENT_SECRET", "client-secret")
    _reset_kv_cache()

    values = {
        "cosmos-key": _secret("cosmos-key-from-vault"),
        "language-key": _secret("language-key-from-vault"),
        "admin-api-key": _secret("admin-key-from-vault"),
    }
    mock_client = MagicMock()
    mock_client.get_secret.side_effect = lambda name: values[name]

    with patch("azure.identity.ClientSecretCredential", return_value=MagicMock()), \
         patch("azure.keyvault.secrets.SecretClient", return_value=mock_client):
        resolved = keyvault.load_secrets_from_key_vault(refresh=True)

    assert resolved == {
        "COSMOS_KEY": "cosmos-key-from-vault",
        "LANGUAGE_KEY": "language-key-from-vault",
        "ADMIN_API_KEY": "admin-key-from-vault",
    }

    with patch("azure.identity.ClientSecretCredential", return_value=MagicMock()), \
         patch("azure.keyvault.secrets.SecretClient", return_value=mock_client):
        settings = get_settings(refresh=True)

    assert settings.cosmos_key == "cosmos-key-from-vault"
    assert settings.language_key == "language-key-from-vault"
    assert settings.admin_api_key == "admin-key-from-vault"
    assert settings.secrets_source == "key-vault"


def test_one_failed_secret_does_not_block_the_others(monkeypatch, clean_env):
    monkeypatch.setenv("KEY_VAULT_URL", "https://kv-tickettriage.vault.azure.net/")
    monkeypatch.setenv("AZURE_TENANT_ID", "tenant-id")
    monkeypatch.setenv("AZURE_CLIENT_ID", "client-id")
    monkeypatch.setenv("AZURE_CLIENT_SECRET", "client-secret")
    _reset_kv_cache()

    def get_secret(name):
        if name == "language-key":
            raise RuntimeError("secret not found")
        return _secret(f"{name}-value")

    mock_client = MagicMock()
    mock_client.get_secret.side_effect = get_secret

    with patch("azure.identity.ClientSecretCredential", return_value=MagicMock()), \
         patch("azure.keyvault.secrets.SecretClient", return_value=mock_client):
        resolved = keyvault.load_secrets_from_key_vault(refresh=True)

    assert resolved == {
        "COSMOS_KEY": "cosmos-key-value",
        "ADMIN_API_KEY": "admin-api-key-value",
    }
    assert "LANGUAGE_KEY" not in resolved
