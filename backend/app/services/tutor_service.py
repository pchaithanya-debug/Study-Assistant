from sqlalchemy.orm import Session

from ..models import User, Conversation, Message
from ..ai import get_ai_provider
from ..ai.context_builder import build_tutor_context
from ..ai.prompts.tutor import TUTOR_SYSTEM, TUTOR_USER, MODES
from ..rag.retriever import retrieve
from .gamification_service import notify


class TutorError(Exception):
    pass


def create_conversation(db: Session, user: User, title: str = "New conversation") -> Conversation:
    conv = Conversation(user_id=user.id, title=title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def get_user_conversations(db: Session, user: User) -> list[Conversation]:
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


def get_user_conversation(db: Session, user: User, conv_id: int) -> Conversation | None:
    return db.query(Conversation).filter(
        Conversation.id == conv_id, Conversation.user_id == user.id
    ).first()


def rename_conversation(db: Session, user: User, conv_id: int, title: str):
    conv = get_user_conversation(db, user, conv_id)
    if not conv:
        raise TutorError("Conversation not found")
    conv.title = title
    db.add(conv)
    db.commit()


def delete_conversation(db: Session, user: User, conv_id: int):
    conv = get_user_conversation(db, user, conv_id)
    if not conv:
        raise TutorError("Conversation not found")
    db.delete(conv)
    db.commit()


def search_conversations(db: Session, user: User, query: str) -> list[Conversation]:
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id, Conversation.title.ilike(f"%{query}%"))
        .order_by(Conversation.updated_at.desc())
        .all()
    )


def chat(db: Session, user: User, message: str, conversation_id: int | None = None,
         subject_id: int | None = None, mode: str | None = None) -> dict:
    if not message.strip():
        raise TutorError("Message cannot be empty")

    conv = None
    if conversation_id:
        conv = get_user_conversation(db, user, conversation_id)
        if not conv:
            raise TutorError("Conversation not found")
    if conv is None:
        conv = Conversation(user_id=user.id, title=message[:60])
        db.add(conv)
        db.flush()

    ctx = build_tutor_context(
        db, user, message,
        subject_id=subject_id,
        conversation_id=conv.id,
    )

    # RAG retrieval for grounding
    doc_context = ""
    sources = []
    try:
        hits = retrieve(db, user.id, message, k=4)
        doc_context = "\n\n".join(
            f"[{i}] (page {c['page_number']}, {_filename(db, c['document_id'])}) {c['text'][:500]}"
            for i, (c, _) in enumerate(hits, 1)
        )
        sources = [
            {
                "document_id": c["document_id"],
                "filename": _filename(db, c["document_id"]),
                "page_number": c["page_number"],
                "snippet": c["text"][:300],
            }
            for c, _ in hits[:3]
        ]
    except Exception:
        pass

    system = TUTOR_SYSTEM.format(
        name=ctx["name"] or "student",
        learning_style=ctx["learning_style"],
        education_level=ctx["education_level"],
        target_score=ctx["target_score"],
        exam_date=ctx["exam_date"] or "not set",
        weak_topics=ctx["weak_topics"],
    )
    mode_label = MODES.get(mode, MODES["normal"])
    user_prompt = TUTOR_USER.format(
        name=ctx["name"] or "student",
        education_level=ctx["education_level"],
        learning_style=ctx["learning_style"],
        subjects=ctx["subjects"],
        weak_topics=ctx["weak_topics"],
        strong_topics=ctx["strong_topics"],
        recent_quiz=ctx["recent_quiz"],
        doc_context=doc_context or "(no document context retrieved)",
        history=ctx["history"],
        mode=mode_label,
        question=message,
    )

    provider = get_ai_provider()
    try:
        reply = provider.chat(system, user_prompt, max_tokens=4000)
    except Exception:
        reply = (
            "I couldn't reach the AI provider just now. Please check your API key in Settings "
            "or start Ollama. Here's a grounded excerpt from your documents that may help:\n\n"
            + (sources[0]["snippet"] if sources else "")
        )

    db.add(Message(conversation_id=conv.id, role="user", content=message))
    msg = Message(conversation_id=conv.id, role="assistant", content=reply)
    db.add(msg)
    db.flush()
    conv.updated_at = msg.created_at
    db.add(conv)
    db.commit()
    db.refresh(msg)

    return {
        "conversation_id": conv.id,
        "message_id": msg.id,
        "reply": reply,
        "sources": sources,
    }


def _filename(db: Session, document_id: int) -> str:
    from ..models import Document
    doc = db.query(Document).filter(Document.id == document_id).first()
    return doc.original_name if doc else "document"
