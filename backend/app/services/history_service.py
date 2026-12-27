from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime
from ..history_database import HistorySessionLocal
from .. import history_models


def create_conversation(title: str) -> history_models.Conversation:
    session: Session = HistorySessionLocal()
    try:
        conv = history_models.Conversation(title=title.strip()[:200])
        session.add(conv)
        session.commit()
        session.refresh(conv)
        return conv
    finally:
        session.close()


def add_message(conversation_id: int, role: str, content: str, response_id: int | None = None, accuracy: float | None = None) -> history_models.Message:
    session: Session = HistorySessionLocal()
    try:
        msg = history_models.Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            response_id=response_id,
            accuracy=accuracy,
        )
        session.add(msg)
        # bump updated_at
        conv = session.query(history_models.Conversation).filter(history_models.Conversation.id == conversation_id).first()
        if conv:
            conv.updated_at = datetime.utcnow()
            session.add(conv)
        session.commit()
        session.refresh(msg)
        return msg
    finally:
        session.close()


def list_conversations(limit: int = 50, offset: int = 0) -> List[history_models.Conversation]:
    session: Session = HistorySessionLocal()
    try:
        rows = (
            session.query(history_models.Conversation)
            .order_by(history_models.Conversation.updated_at.desc())
            .limit(limit)
            .offset(offset)
            .all()
        )
        return rows
    finally:
        session.close()


def get_messages(conversation_id: int) -> List[history_models.Message]:
    session: Session = HistorySessionLocal()
    try:
        rows = (
            session.query(history_models.Message)
            .filter(history_models.Message.conversation_id == conversation_id)
            .order_by(history_models.Message.created_at.asc())
            .all()
        )
        return rows
    finally:
        session.close()


def rename_conversation(conversation_id: int, title: str) -> Optional[history_models.Conversation]:
    session: Session = HistorySessionLocal()
    try:
        conv = session.query(history_models.Conversation).filter(history_models.Conversation.id == conversation_id).first()
        if not conv:
            return None
        conv.title = (title or "").strip()[:200] or conv.title
        conv.updated_at = datetime.utcnow()
        session.add(conv)
        session.commit()
        session.refresh(conv)
        return conv
    finally:
        session.close()


def delete_conversation(conversation_id: int) -> bool:
    session: Session = HistorySessionLocal()
    try:
        conv = session.query(history_models.Conversation).filter(history_models.Conversation.id == conversation_id).first()
        if not conv:
            return False
        session.delete(conv)
        session.commit()
        return True
    finally:
        session.close()
