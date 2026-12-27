from fastapi import APIRouter, HTTPException
from typing import List
from .. import schemas
from ..services import history_service

router = APIRouter(prefix="/conversations", tags=["history"])


@router.post("", response_model=schemas.ConversationItem)
async def create_conversation(payload: schemas.ConversationCreate):
    title = (payload.title or "New chat").strip() or "New chat"
    conv = history_service.create_conversation(title)
    return schemas.ConversationItem(id=conv.id, title=conv.title, created_at=str(conv.created_at), updated_at=str(conv.updated_at))


@router.get("", response_model=List[schemas.ConversationItem])
async def list_conversations(limit: int = 50, offset: int = 0):
    rows = history_service.list_conversations(limit=limit, offset=offset)
    return [schemas.ConversationItem(id=r.id, title=r.title, created_at=str(r.created_at), updated_at=str(r.updated_at)) for r in rows]


@router.get("/{conversation_id}", response_model=List[schemas.MessageItem])
async def get_conversation_messages(conversation_id: int):
    rows = history_service.get_messages(conversation_id)
    if rows is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return [
        schemas.MessageItem(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            content=m.content,
            response_id=getattr(m, "response_id", None),
            accuracy=getattr(m, "accuracy", None),
            created_at=str(m.created_at),
        )
        for m in rows
    ]

@router.patch("/{conversation_id}", response_model=schemas.ConversationItem)
async def rename_conversation(conversation_id: int, payload: schemas.ConversationCreate):
    title = (payload.title or "").strip()
    conv = history_service.rename_conversation(conversation_id, title)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return schemas.ConversationItem(id=conv.id, title=conv.title, created_at=str(conv.created_at), updated_at=str(conv.updated_at))


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: int):
    ok = history_service.delete_conversation(conversation_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}

