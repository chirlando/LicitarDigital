from typing import Any, Dict

import hvac


def read_vault_secrets(addr: str, token: str, secret_path: str) -> Dict[str, Any]:
    client = hvac.Client(url=addr, token=token)
    if not client.is_authenticated():
        return {}

    response = client.secrets.kv.v2.read_secret_version(path=secret_path)
    return response.get("data", {}).get("data", {})
