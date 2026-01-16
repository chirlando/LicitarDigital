from typing import Optional

import requests

from app.core.config import get_settings


def send_telegram_alert(message: str) -> Optional[dict]:
    settings = get_settings()
    if not settings.telegram_token or not settings.telegram_chat_id:
        return None

    url = f"https://api.telegram.org/bot{settings.telegram_token}/sendMessage"
    payload = {"chat_id": settings.telegram_chat_id, "text": message}
    response = requests.post(url, json=payload, timeout=15)
    response.raise_for_status()
    return response.json()
