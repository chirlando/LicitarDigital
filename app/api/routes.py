from datetime import datetime
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import AuditLog, BidSuggestion, Message, WebhookRegistration
from app.schemas import BidSuggestionCreate, BidSuggestionResponse, WebhookChatPayload, WebhookRegisterRequest
from app.services.bids import send_bid_placeholder
from app.services.licitar_client import LicitarClient
from app.services.telegram import send_telegram_alert
from app.services.time_utils import parse_timestamp

router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@router.post("/webhook/chat")
def receive_chat_webhook(
    payload: WebhookChatPayload,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    settings = get_settings()
    if settings.internal_webhook_token:
        expected = f"Bearer {settings.internal_webhook_token}"
        if authorization != expected:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    message = Message(
        chat_id=str(payload.chatId),
        process_id=str(payload.processId),
        sender=payload.sender,
        message=payload.message,
        created_at=parse_timestamp(payload.timestamp),
        raw=payload.model_dump(),
    )
    try:
        db.add(message)
        db.commit()
    except IntegrityError:
        db.rollback()
        return {"status": "duplicate"}

    audit = AuditLog(
        action="webhook_message_received",
        entity_type="message",
        entity_id=str(payload.chatId),
        payload=payload.model_dump(),
    )
    db.add(audit)
    db.commit()

    alert_text = f"Nova mensagem no processo {payload.processId}: {payload.sender} - {payload.message}"
    send_telegram_alert(alert_text)

    return {"status": "received"}


@router.post("/admin/webhooks/chat/register")
def register_webhook(payload: WebhookRegisterRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    client = LicitarClient()
    result = client.register_chat_webhook(payload.model_dump())
    webhook_id = str(result.get("id") or result.get("data", {}).get("id") or payload.processId)

    registration = WebhookRegistration(
        id=webhook_id,
        process_id=payload.processId,
        url=payload.url,
        raw=result,
    )
    db.merge(registration)

    audit = AuditLog(
        action="webhook_registered",
        entity_type="webhook",
        entity_id=webhook_id,
        payload=result,
    )
    db.add(audit)
    db.commit()
    return result


@router.get("/admin/webhooks/chat")
def list_webhooks(processId: str | None = None) -> Dict[str, Any]:
    client = LicitarClient()
    params = {"processId": processId} if processId else None
    return client.list_chat_webhooks(params=params)


@router.delete("/admin/webhooks/chat/{webhook_id}")
def delete_webhook(webhook_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    client = LicitarClient()
    result = client.delete_chat_webhook(webhook_id)

    audit = AuditLog(
        action="webhook_deleted",
        entity_type="webhook",
        entity_id=webhook_id,
        payload=result,
    )
    db.add(audit)
    db.commit()
    return result


@router.post("/api/bids/suggest", response_model=BidSuggestionResponse)
def create_bid_suggestion(payload: BidSuggestionCreate, db: Session = Depends(get_db)) -> BidSuggestion:
    bid = BidSuggestion(
        process_id=payload.process_id,
        lot_id=payload.lot_id,
        suggested_value=payload.suggested_value,
        justification=payload.justification,
        status="pending",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(bid)
    db.commit()
    db.refresh(bid)

    audit = AuditLog(
        action="bid_suggestion_created",
        entity_type="bid_suggestion",
        entity_id=str(bid.id),
        payload=payload.model_dump(),
    )
    db.add(audit)
    db.commit()
    return bid


@router.post("/api/bids/{bid_id}/confirm", response_model=BidSuggestionResponse)
def confirm_bid_suggestion(bid_id: int, db: Session = Depends(get_db)) -> BidSuggestion:
    bid = db.get(BidSuggestion, bid_id)
    if not bid:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bid suggestion not found")

    bid.status = "confirmed"
    bid.updated_at = datetime.utcnow()
    db.commit()

    result = send_bid_placeholder(
        {
            "process_id": bid.process_id,
            "lot_id": bid.lot_id,
            "suggested_value": float(bid.suggested_value),
        }
    )

    bid.status = "sent" if result.get("status") == "sent" else "pending"
    bid.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(bid)

    audit = AuditLog(
        action="bid_suggestion_confirmed",
        entity_type="bid_suggestion",
        entity_id=str(bid.id),
        payload=result,
    )
    db.add(audit)
    db.commit()
    return bid
