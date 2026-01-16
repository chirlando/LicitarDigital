from datetime import datetime
from typing import Any, Dict, Iterable

from celery import Celery
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import AuditLog, ChatCursor, Message, Process, LotItem
from app.services.licitar_client import LicitarClient
from app.services.time_utils import parse_timestamp

settings = get_settings()
celery_app = Celery("licitar", broker=settings.redis_url, backend=settings.redis_url)

celery_app.conf.beat_schedule = {
    "poll-chats": {
        "task": "app.tasks.poll_all_chats",
        "schedule": 60.0,
    },
    "sync-processes": {
        "task": "app.tasks.sync_processes",
        "schedule": 300.0,
    },
}


def _extract_items(response: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    return response.get("data") or response.get("items") or response.get("chats") or []


def _extract_next_offset(response: Dict[str, Any]) -> int | None:
    return response.get("nextOffset") or response.get("next_offset")


@celery_app.task(name="app.tasks.poll_all_chats")
def poll_all_chats() -> None:
    with SessionLocal() as db:
        process_ids = [row[0] for row in db.query(Process.id).all()]

    for process_id in process_ids:
        poll_chats_for_process(process_id)


@celery_app.task(name="app.tasks.poll_chats_for_process")
def poll_chats_for_process(process_id: str) -> None:
    client = LicitarClient()
    with SessionLocal() as db:
        cursor = db.get(ChatCursor, process_id)
        offset = 0
        items: list[Dict[str, Any]] = []

        while True:
            response = client.list_chats(process_id=process_id, limit=50, offset=offset)
            items = list(_extract_items(response))
            if not items:
                break

            _save_chat_messages(db, process_id, items)
            next_offset = _extract_next_offset(response)
            if next_offset is None:
                break
            offset = next_offset

        latest_id = cursor.last_chat_id if cursor else None
        if items:
            latest_id = str(items[-1].get("chatId") or items[-1].get("id"))
        if cursor:
            cursor.last_chat_id = latest_id
            cursor.updated_at = datetime.utcnow()
        else:
            cursor = ChatCursor(process_id=process_id, last_chat_id=latest_id, updated_at=datetime.utcnow())
            db.add(cursor)
        db.commit()


def _save_chat_messages(db: Session, process_id: str, items: Iterable[Dict[str, Any]]) -> None:
    for item in items:
        chat_id = str(item.get("chatId") or item.get("id"))
        message = Message(
            chat_id=chat_id,
            process_id=process_id,
            sender=item.get("sender"),
            message=item.get("message"),
            created_at=parse_timestamp(item.get("timestamp")),
            raw=item,
        )
        try:
            db.add(message)
            db.commit()
        except IntegrityError:
            db.rollback()


@celery_app.task(name="app.tasks.sync_processes")
def sync_processes() -> None:
    client = LicitarClient()
    response = client.list_processes()
    processes = _extract_items(response)

    with SessionLocal() as db:
        for process in processes:
            process_id = str(process.get("id"))
            db.merge(
                Process(
                    id=process_id,
                    process_number=process.get("processNumber"),
                    published_date=parse_timestamp(process.get("publishedDate")),
                    start_dispute_datetime=parse_timestamp(process.get("startDateTimeToDispute")),
                    raw=process,
                )
            )
            db.commit()
            sync_process_detail(db, client, process_id)

        audit = AuditLog(
            action="processes_synced",
            entity_type="process",
            entity_id="bulk",
            payload={"count": len(processes)},
        )
        db.add(audit)
        db.commit()


def sync_process_detail(db: Session, client: LicitarClient, process_id: str) -> None:
    detail = client.get_process(process_id, include="lots")
    items = detail.get("lots") or detail.get("data", {}).get("lots") or []

    for lot in items:
        db.merge(
            LotItem(
                lot_id=str(lot.get("lotId") or lot.get("id")),
                process_id=process_id,
                bid_amount_difference=lot.get("bidAmountDifference"),
                decimal_places=lot.get("decimalPlaces"),
                lot_status=lot.get("lotStatus"),
                raw=lot,
            )
        )
    db.commit()
