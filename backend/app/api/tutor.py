"""Conversational AI Tutor API routes with RAG citations."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import utcnow
from app.database.session import get_db
from app.models.tutor import TutorConversation, TutorMessage
from app.models.user import User
from app.schemas.learning import TutorChatRequest, TutorConversationOut, TutorMessageOut
from app.services.ai.provider import llm_adapter
from app.services.tutor.service import generate_tutor_reply

router = APIRouter(prefix="/api/tutor", tags=["tutor"])


@router.get("/status")
def tutor_status():
    return {
        "llm_provider": llm_adapter.configured_provider,
        "llm_available": llm_adapter.is_available,
        "modes": ["simple", "step_by_step", "practice", "socratic", "revision", "code"],
    }


@router.post("/chat")
def tutor_chat(
    payload: TutorChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv: TutorConversation | None = None
    if payload.conversation_id:
        conv = (
            db.query(TutorConversation)
            .filter(TutorConversation.id == payload.conversation_id, TutorConversation.user_id == user.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        conv.mode = payload.mode
        if payload.document_ids:
            conv.document_ids = payload.document_ids
        if payload.topic_id is not None:
            conv.topic_id = payload.topic_id
    else:
        title = payload.message.strip()[:70] + ("..." if len(payload.message.strip()) > 70 else "")
        conv = TutorConversation(
            user_id=user.id,
            title=title or "Study Session",
            mode=payload.mode,
            document_ids=payload.document_ids,
            topic_id=payload.topic_id,
        )
        db.add(conv)
        db.flush()

    history = (
        db.query(TutorMessage)
        .filter(TutorMessage.conversation_id == conv.id)
        .order_by(TutorMessage.created_at.asc())
        .all()
    )

    user_msg = TutorMessage(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
        mode=payload.mode,
        knowledge_basis="user_input",
    )
    db.add(user_msg)
    db.flush()

    result = generate_tutor_reply(
        db=db,
        user_id=user.id,
        message=payload.message.strip(),
        mode=payload.mode,
        history=history,
        document_ids=conv.document_ids or None,
        topic_id=conv.topic_id,
    )

    assistant_msg = TutorMessage(
        conversation_id=conv.id,
        role="assistant",
        content=result["content"],
        mode=payload.mode,
        source_references=result["source_references"],
        knowledge_basis=result["knowledge_basis"],
        suggested_followups=result["suggested_followups"],
    )
    db.add(assistant_msg)
    conv.updated_at = utcnow()
    db.commit()
    db.refresh(conv)
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return {
        "conversation_id": conv.id,
        "title": conv.title,
        "user_message": TutorMessageOut.model_validate(user_msg).model_dump(mode="json"),
        "assistant_message": TutorMessageOut.model_validate(assistant_msg).model_dump(mode="json"),
    }


@router.get("/conversations", response_model=List[TutorConversationOut])
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = (
        db.query(TutorConversation)
        .filter(TutorConversation.user_id == user.id)
        .order_by(TutorConversation.updated_at.desc())
        .all()
    )
    return [
        TutorConversationOut(
            id=c.id,
            title=c.title,
            mode=c.mode,
            document_ids=c.document_ids or [],
            topic_id=c.topic_id,
            created_at=c.created_at,
            updated_at=c.updated_at,
            message_count=len(c.messages),
            messages=[],
        )
        for c in convs
    ]


@router.get("/conversations/{conv_id}", response_model=TutorConversationOut)
def get_conversation(conv_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = (
        db.query(TutorConversation)
        .filter(TutorConversation.id == conv_id, TutorConversation.user_id == user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return TutorConversationOut(
        id=conv.id,
        title=conv.title,
        mode=conv.mode,
        document_ids=conv.document_ids or [],
        topic_id=conv.topic_id,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=len(conv.messages),
        messages=[TutorMessageOut.model_validate(m) for m in conv.messages],
    )


@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = (
        db.query(TutorConversation)
        .filter(TutorConversation.id == conv_id, TutorConversation.user_id == user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
    return {"deleted": True}
