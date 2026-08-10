"""Flashcard generation and spaced repetition."""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ..models import User, Flashcard, FlashcardReview, QuizAnswer, DocumentChunk, Topic, Subject
from ..ai import get_ai_provider
from ..ai.prompts.flashcards import flashcard_prompt
from ..ai.rule_provider import generate_flashcards_from_text, enrich_context
from ..services.gamification_service import add_xp, check_and_unlock, notify


class FlashcardError(Exception):
    pass


def _source_text(db, user_id: int, document_id: int | None = None,
                 topic_id: int | None = None, subject_id: int | None = None) -> tuple[str, list[str]]:
    q = db.query(DocumentChunk).filter(DocumentChunk.user_id == user_id)
    topics = []
    if topic_id:
        q = q.filter(DocumentChunk.topic_id == topic_id)
        topic = db.query(Topic).filter(Topic.id == topic_id).first()
        if topic:
            topics = [topic.name]
    elif document_id:
        q = q.filter(DocumentChunk.document_id == document_id)
    elif subject_id:
        q = q.filter(DocumentChunk.subject_id == subject_id)
        topics = [t.name for t in db.query(Topic).filter(Topic.subject_id == subject_id).all()]
    chunks = q.order_by(DocumentChunk.chunk_index).limit(80).all()
    text = "\n\n".join(c.text for c in chunks)[:12000]
    if not text and topics:
        text = "Topics: " + ", ".join(topics) + ". Create flashcards covering these topics."
    return text, topics


def generate_flashcards(db: Session, user: User, *, document_id: int | None = None,
                        topic_id: int | None = None, subject_id: int | None = None,
                        count: int = 10, source: str = "topic") -> list[Flashcard]:
    if count < 1 or count > 50:
        raise FlashcardError("Count must be between 1 and 50")
    text, topics = _source_text(db, user.id, document_id, topic_id, subject_id)
    if not text.strip():
        raise FlashcardError("No study material available to generate flashcards from.")
    text = enrich_context(text, topics)

    cards = _ai_flashcards(text, count, topics)
    if not cards:
        cards = generate_flashcards_from_text(text, count)
    if not cards:
        raise FlashcardError("Could not generate flashcards from the available material.")

    subj_id = None
    topic_obj = None
    if topic_id:
        topic_obj = db.query(Topic).filter(Topic.id == topic_id).first()
        subj_id = topic_obj.subject_id if topic_obj else None
    elif subject_id:
        subj_id = subject_id

    created = []
    for c in cards[:count]:
        fc = Flashcard(
            user_id=user.id,
            subject_id=subj_id,
            topic_id=topic_id,
            question=c["question"],
            answer=c["answer"],
            source=source,
            difficulty=c.get("difficulty", "Medium"),
            next_review_at=datetime.now(timezone.utc),
        )
        db.add(fc)
        created.append(fc)
    db.commit()
    for fc in created:
        db.refresh(fc)
    notify(db, user.id, f"Generated {len(created)} flashcards",
           "New flashcards are ready to review.", "flashcard", "/flashcards")
    db.commit()
    return created


def _ai_flashcards(text: str, count: int, topics: list[str]) -> list[dict]:
    provider = get_ai_provider()
    if provider.name == "mock":
        return []
    try:
        system, user_prompt = flashcard_prompt(text[:8000], count)
        data = provider.generate_json(system, user_prompt, "flashcards")
        if not data or not isinstance(data.get("flashcards"), list):
            return []
        out = []
        for c in data["flashcards"]:
            q = str(c.get("question", "")).strip()
            a = str(c.get("answer", "")).strip()
            if q and a:
                out.append({
                    "question": q,
                    "answer": a,
                    "difficulty": c.get("difficulty", "Medium"),
                    "topic": c.get("topic", topics[0] if topics else ""),
                })
        return out
    except Exception:
        return []


def due_flashcards(db: Session, user: User, limit: int = 30) -> list[Flashcard]:
    now = datetime.now(timezone.utc)
    return (
        db.query(Flashcard)
        .filter(
            Flashcard.user_id == user.id,
            Flashcard.next_review_at.is_(None) | (Flashcard.next_review_at <= now),
        )
        .order_by(Flashcard.next_review_at.asc().nullsfirst())
        .limit(limit)
        .all()
    )


def due_count(db: Session, user: User) -> int:
    now = datetime.now(timezone.utc)
    return (
        db.query(Flashcard)
        .filter(
            Flashcard.user_id == user.id,
            Flashcard.next_review_at.is_(None) | (Flashcard.next_review_at <= now),
        )
        .count()
    )


def review_flashcard(db: Session, user: User, card_id: int, rating: str) -> Flashcard:
    if rating not in ("again", "hard", "good", "easy"):
        raise FlashcardError("Invalid rating")
    card = db.query(Flashcard).filter(Flashcard.id == card_id, Flashcard.user_id == user.id).first()
    if not card:
        raise FlashcardError("Flashcard not found")

    now = datetime.now(timezone.utc)
    db.add(FlashcardReview(user_id=user.id, flashcard_id=card.id, rating=rating))

    if rating == "again":
        card.interval_days = 0
        card.ease = max(1.3, card.ease - 0.2)
    elif rating == "hard":
        card.interval_days = max(1, card.interval_days * 1.2)
        card.ease = max(1.3, card.ease - 0.15)
    elif rating == "good":
        card.interval_days = _next_interval(card.interval_days)
        card.ease = max(1.3, card.ease + 0.0)
    elif rating == "easy":
        card.interval_days = _next_interval(card.interval_days) * 2
        card.ease = card.ease + 0.15

    if card.interval_days == 0:
        card.next_review_at = now + timedelta(minutes=10)
    else:
        card.next_review_at = now + timedelta(days=card.interval_days)
    card.review_count += 1
    card.last_reviewed_at = now
    db.add(card)

    add_xp(db, user, 5, "flashcard")
    check_and_unlock(db, user)
    db.commit()
    db.refresh(card)
    return card


def _next_interval(current: int) -> int:
    if current == 0:
        return 1
    if current == 1:
        return 3
    if current == 3:
        return 6
    return min(30, int(current * 2.5))


def cards_from_quiz_mistakes(db: Session, user: User) -> list[Flashcard]:
    """Create flashcards from incorrect quiz answers."""
    wrong = (
        db.query(QuizAnswer)
        .filter(QuizAnswer.is_correct.is_(False))
        .order_by(QuizAnswer.id.desc())
        .limit(20)
        .all()
    )
    created = []
    existing_q = {f.question.lower() for f in db.query(Flashcard).filter(Flashcard.user_id == user.id).all()}
    for ans in wrong:
        q = ans.question
        text = q.text if q else ""
        if not text or text.lower() in existing_q:
            continue
        existing_q.add(text.lower())
        fc = Flashcard(
            user_id=user.id,
            question=f"Revisit: {text[:200]}",
            answer=q.correct_answer if q else "",
            source="quiz",
            difficulty="Medium",
            next_review_at=datetime.now(timezone.utc),
        )
        db.add(fc)
        created.append(fc)
    if created:
        db.commit()
    return created
