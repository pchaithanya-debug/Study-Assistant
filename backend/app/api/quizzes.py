from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models import User, Quiz, Question
from ..schemas import (
    QuizGenerateIn, QuizOut, QuizSubmitIn, QuizAttemptOut, QuizListOut,
)
from ..services.quiz_service import (
    generate_quiz, submit_quiz, get_user_quizzes, get_user_quiz, quiz_summary,
    QuizError,
)
from ..services.exam_service import create_exam
from .deps import get_current_user

router = APIRouter(prefix="/api/quizzes", tags=["quizzes"])


@router.post("/generate", response_model=QuizOut, status_code=201)
def generate_quiz_endpoint(data: QuizGenerateIn, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    try:
        quiz = generate_quiz(
            db, user,
            subject_id=data.subject_id,
            topic_id=data.topic_id,
            document_id=data.document_id,
            source=data.source,
            question_count=data.question_count,
            difficulty=data.difficulty,
            question_type=data.question_type,
            duration_minutes=data.duration_minutes,
            topics=data.topics,
        )
    except QuizError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _quiz_out(quiz)


@router.post("/exam", response_model=QuizOut, status_code=201)
def generate_exam_endpoint(data: dict, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    try:
        quiz = create_exam(
            db, user,
            subject_id=data.get("subject_id"),
            topics=data.get("topics"),
            question_count=data.get("question_count", 10),
            duration_minutes=data.get("duration_minutes", 15),
            difficulty=data.get("difficulty", "Medium"),
        )
    except (ValueError, QuizError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _quiz_out(quiz)


@router.get("", response_model=list[QuizListOut])
def list_quizzes_endpoint(db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    quizzes = get_user_quizzes(db, user)
    return [quiz_summary(db, q) for q in quizzes]


@router.get("/{quiz_id}", response_model=QuizOut)
def get_quiz_endpoint(quiz_id: int, db: Session = Depends(get_db),
                      user: User = Depends(get_current_user)):
    quiz = get_user_quiz(db, user, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    return _quiz_out(quiz, include_answers=True)


@router.post("/{quiz_id}/submit", response_model=QuizAttemptOut)
def submit_quiz_endpoint(quiz_id: int, data: QuizSubmitIn, db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    quiz = get_user_quiz(db, user, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")
    try:
        answers = {a.question_id: a.answer for a in data.answers}
        return submit_quiz(db, user, quiz_id, answers, data.time_taken_seconds)
    except QuizError as e:
        raise HTTPException(status_code=400, detail=str(e))


def _quiz_out(quiz: Quiz, include_answers: bool = False) -> QuizOut:
    questions = []
    for q in quiz.questions:
        questions.append({
            "id": q.id,
            "text": q.text,
            "question_type": q.question_type,
            "difficulty": q.difficulty,
            "options": q.options or [],
            "topic": q.topic or "",
            "marks": q.marks or 1,
            "explanation": q.explanation if include_answers else None,
        })
    return QuizOut(
        id=quiz.id,
        title=quiz.title,
        difficulty=quiz.difficulty,
        question_type=quiz.question_type,
        duration_minutes=quiz.duration_minutes,
        source=quiz.source,
        status=quiz.status,
        subject_id=quiz.subject_id,
        topic_id=quiz.topic_id,
        document_id=quiz.document_id,
        created_at=quiz.created_at,
        questions=questions,
    )
