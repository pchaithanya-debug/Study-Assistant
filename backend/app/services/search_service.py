from sqlalchemy.orm import Session

from ..models import (
    User, Subject, Topic, Document, Conversation, Quiz, Flashcard,
)


def global_search(db: Session, user: User, query: str, limit: int = 20) -> list[dict]:
    q = query.strip()
    if not q:
        return []
    like = f"%{q}%"
    results = []

    for s in db.query(Subject).filter(Subject.user_id == user.id, Subject.name.ilike(like)).limit(5):
        results.append({"type": "subject", "id": s.id, "title": s.name, "subtitle": s.skill_level, "link": f"/dashboard"})

    for t in db.query(Topic).filter(Topic.user_id == user.id, Topic.name.ilike(like)).limit(5):
        results.append({"type": "topic", "id": t.id, "title": t.name, "subtitle": "Topic", "link": "/quizzes"})

    for d in db.query(Document).filter(Document.user_id == user.id, Document.original_name.ilike(like)).limit(5):
        results.append({"type": "document", "id": d.id, "title": d.original_name, "subtitle": d.status, "link": f"/documents/{d.id}"})

    for c in db.query(Conversation).filter(Conversation.user_id == user.id, Conversation.title.ilike(like)).limit(5):
        results.append({"type": "conversation", "id": c.id, "title": c.title, "subtitle": "Conversation", "link": "/tutor"})

    for z in db.query(Quiz).filter(Quiz.user_id == user.id, Quiz.title.ilike(like)).limit(5):
        results.append({"type": "quiz", "id": z.id, "title": z.title, "subtitle": z.difficulty, "link": f"/quizzes/{z.id}"})

    for f in db.query(Flashcard).filter(Flashcard.user_id == user.id, Flashcard.question.ilike(like)).limit(5):
        results.append({"type": "flashcard", "id": f.id, "title": f.question[:80], "subtitle": "Flashcard", "link": "/flashcards"})

    return results[:limit]
