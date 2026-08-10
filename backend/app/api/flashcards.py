from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User, Flashcard, Subject
from ..schemas import FlashcardOut, FlashcardGenerateIn, FlashcardReviewIn
from ..services.flashcard_service import (
    generate_flashcards, due_flashcards, review_flashcard, cards_from_quiz_mistakes,
    FlashcardError,
)
from .deps import get_current_user

router = APIRouter(prefix="/api/flashcards", tags=["flashcards"])


def _fc_out(fc: Flashcard, db: Session) -> FlashcardOut:
    subject_name = None
    if fc.subject_id:
        s = db.query(Subject).filter(Subject.id == fc.subject_id).first()
        subject_name = s.name if s else None
    return FlashcardOut(
        id=fc.id,
        question=fc.question,
        answer=fc.answer,
        source=fc.source,
        difficulty=fc.difficulty,
        interval_days=fc.interval_days,
        review_count=fc.review_count,
        next_review_at=fc.next_review_at,
        subject_id=fc.subject_id,
        topic_id=fc.topic_id,
        subject_name=subject_name,
    )


@router.post("/generate", response_model=list[FlashcardOut], status_code=201)
def generate_flashcards_endpoint(data: FlashcardGenerateIn, db: Session = Depends(get_db),
                                 user: User = Depends(get_current_user)):
    try:
        cards = generate_flashcards(
            db, user,
            document_id=data.document_id,
            topic_id=data.topic_id,
            subject_id=data.subject_id,
            count=data.count,
            source=data.source,
        )
    except FlashcardError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return [_fc_out(c, db) for c in cards]


@router.get("", response_model=list[FlashcardOut])
def list_flashcards_endpoint(db: Session = Depends(get_db),
                             user: User = Depends(get_current_user)):
    cards = db.query(Flashcard).filter(Flashcard.user_id == user.id).order_by(Flashcard.created_at.desc()).limit(200).all()
    return [_fc_out(c, db) for c in cards]


@router.get("/due", response_model=list[FlashcardOut])
def due_flashcards_endpoint(db: Session = Depends(get_db),
                            user: User = Depends(get_current_user)):
    return [_fc_out(c, db) for c in due_flashcards(db, user)]


@router.post("/generate-from-mistakes", response_model=list[FlashcardOut])
def generate_from_mistakes_endpoint(db: Session = Depends(get_db),
                                    user: User = Depends(get_current_user)):
    cards = cards_from_quiz_mistakes(db, user)
    return [_fc_out(c, db) for c in cards]


@router.post("/{card_id}/review", response_model=FlashcardOut)
def review_flashcard_endpoint(card_id: int, data: FlashcardReviewIn,
                              db: Session = Depends(get_db),
                              user: User = Depends(get_current_user)):
    try:
        card = review_flashcard(db, user, card_id, data.rating)
    except FlashcardError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return _fc_out(card, db)


@router.delete("/{card_id}", status_code=204)
def delete_flashcard_endpoint(card_id: int, db: Session = Depends(get_db),
                              user: User = Depends(get_current_user)):
    card = db.query(Flashcard).filter(
        Flashcard.id == card_id, Flashcard.user_id == user.id
    ).first()
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")
    db.delete(card)
    db.commit()
