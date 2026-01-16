from typing import Any, Dict


def send_bid_placeholder(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "status": "pending",
        "message": "Endpoint de envio de lance não disponível. TODO: integrar com endpoint oficial quando fornecido.",
        "payload": payload,
    }
