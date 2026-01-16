from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, Integer, Numeric, String, Text, UniqueConstraint

from app.core.db import Base


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    chat_id = Column(String, unique=True, nullable=False)
    process_id = Column(String, nullable=False, index=True)
    sender = Column(String, nullable=True)
    message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=True)
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    raw = Column(JSON, nullable=True)


class Process(Base):
    __tablename__ = "processes"

    id = Column(String, primary_key=True)
    process_number = Column(String, nullable=True)
    published_date = Column(DateTime, nullable=True)
    start_dispute_datetime = Column(DateTime, nullable=True)
    raw = Column(JSON, nullable=True)


class LotItem(Base):
    __tablename__ = "lots_items"

    id = Column(Integer, primary_key=True)
    lot_id = Column(String, nullable=False)
    process_id = Column(String, nullable=False, index=True)
    bid_amount_difference = Column(Numeric, nullable=True)
    decimal_places = Column(Integer, nullable=True)
    lot_status = Column(String, nullable=True)
    raw = Column(JSON, nullable=True)

    __table_args__ = (UniqueConstraint("lot_id", "process_id", name="uq_lot_process"),)


class WebhookRegistration(Base):
    __tablename__ = "webhooks"

    id = Column(String, primary_key=True)
    process_id = Column(String, nullable=False)
    url = Column(String, nullable=False)
    raw = Column(JSON, nullable=True)


class BidSuggestion(Base):
    __tablename__ = "bid_suggestions"

    id = Column(Integer, primary_key=True)
    process_id = Column(String, nullable=False, index=True)
    lot_id = Column(String, nullable=True)
    suggested_value = Column(Numeric, nullable=False)
    justification = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    action = Column(String, nullable=False)
    entity_type = Column(String, nullable=False)
    entity_id = Column(String, nullable=False)
    payload = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class ChatCursor(Base):
    __tablename__ = "chat_cursors"

    process_id = Column(String, primary_key=True)
    last_chat_id = Column(String, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
