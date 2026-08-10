from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User, Conversation, Message
from ..schemas import TutorChatIn, TutorChatOut, ConversationOut, ConversationDetailOut
from ..services.tutor_service import (
    chat, create_conversation, get_user_conversations, get_user_conversation,
    rename_conversation, delete_conversation, search_conversations, TutorError,
)
from .deps import get_current_user

router = APIRouter(prefix="/api/tutor", tags=["tutor"])


@router.post("/chat", response_model=TutorChatOut)
def chat_endpoint(data: TutorChatIn, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    try:
        result = chat(
            db, user, data.message,
            conversation_id=data.conversation_id,
            subject_id=data.subject_id,
            mode=data.mode,
        )
    except TutorError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return result


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations_endpoint(q: str = "", db: Session = Depends(get_db),
                                user: User = Depends(get_current_user)):
    if q:
        return search_conversations(db, user, q)
    return get_user_conversations(db, user)


@router.post("/conversations", response_model=ConversationOut, status_code=201)
def create_conversation_endpoint(db: Session = Depends(get_db),
                                 user: User = Depends(get_current_user)):
    return create_conversation(db, user)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut)
def get_conversation_endpoint(conversation_id: int, db: Session = Depends(get_db),
                              user: User = Depends(get_current_user)):
    conv = get_user_conversation(db, user, conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.id.asc()).all()
    return {**conv.__dict__, "messages": msgs}


@router.patch("/conversations/{conversation_id}", response_model=ConversationOut)
def rename_conversation_endpoint(conversation_id: int, body: dict, db: Session = Depends(get_db),
                                 user: User = Depends(get_current_user)):
    try:
        rename_conversation(db, user, conversation_id, body.get("title", ""))
    except TutorError as e:
        raise HTTPException(status_code=404, detail=str(e))
    conv = get_user_conversation(db, user, conversation_id)
    return conv


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation_endpoint(conversation_id: int, db: Session = Depends(get_db),
                                 user: User = Depends(get_current_user)):
    try:
        delete_conversation(db, user, conversation_id)
    except TutorError as e:
        raise HTTPException(status_code=404, detail=str(e))
