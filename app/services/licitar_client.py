import base64
import time
from typing import Any, Dict, Optional

import requests

from app.core.config import get_settings


class LicitarClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.licitar_base_url.rstrip("/")
        self.client_id = getattr(settings, "clientId", None) or getattr(settings, "client_id", None)
        self.client_secret = getattr(settings, "clientSecret", None) or getattr(settings, "client_secret", None)

    def _headers(self) -> Dict[str, str]:
        credentials = f"{self.client_id}:{self.client_secret}".encode("utf-8")
        token = base64.b64encode(credentials).decode("utf-8")
        return {"Authorization": f"Basic {token}"}

    def _request(self, method: str, path: str, params: Optional[Dict[str, Any]] = None, json: Any = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        delay = 1
        for _ in range(5):
            response = requests.request(method, url, headers=self._headers(), params=params, json=json, timeout=30)
            if response.status_code != 429:
                response.raise_for_status()
                return response.json()
            time.sleep(delay)
            delay = min(delay * 2, 30)
        response.raise_for_status()
        return response.json()

    def list_processes(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self._request("GET", "/process", params=params)

    def get_process(self, process_id: str, include: Optional[str] = None) -> Dict[str, Any]:
        params: Dict[str, Any] = {"id": process_id}
        if include:
            params["include"] = include
        return self._request("GET", "/process", params=params)

    def list_process_documents(self, process_id: str) -> Dict[str, Any]:
        return self._request("GET", "/processDocuments", params={"processId": process_id})

    def list_chats(self, process_id: str, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
        return self._request("GET", "/chats", params={"processId": process_id, "limit": limit, "offset": offset})

    def register_chat_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/webhooks/chat", json=payload)

    def list_chat_webhooks(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self._request("GET", "/webhooks/chat", params=params)

    def delete_chat_webhook(self, webhook_id: str) -> Dict[str, Any]:
        return self._request("DELETE", "/webhooks/chat", params={"id": webhook_id})

    def get_process_notice(self, notice_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/process-notice/id={notice_id}")

    def get_process_request(self, request_id: str, request_type: str) -> Dict[str, Any]:
        return self._request("GET", f"/process-requests/", params={"id": request_id, "type": request_type})
