from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel


class WebhookChatPayload(BaseModel):
    timestamp: Optional[datetime] = None
    processId: str
    sender: Optional[str] = None
    message: Optional[str] = None
    chatId: str


class WebhookRegisterRequest(BaseModel):
    processId: str
    url: str
    method: str = "POST"
    headers: list[str] | None = None


class BidSuggestionCreate(BaseModel):
    process_id: str
    lot_id: Optional[str] = None
    suggested_value: float
    justification: Optional[str] = None


class BidSuggestionResponse(BaseModel):
    id: int
    process_id: str
    lot_id: Optional[str]
    suggested_value: float
    justification: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime


class AuditLogResponse(BaseModel):
    id: int
    action: str
    entity_type: str
    entity_id: str
    payload: Dict[str, Any] | None
    created_at: datetime
