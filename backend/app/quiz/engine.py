"""Quiz scoring engine."""
from typing import Optional

from sqlalchemy.orm import Session

from ..models import Question, QuizAttempt, QuizAnswer


def score_quiz(db: Session, user_id: int, quiz_id: int, answers: dict[int, str],
               time_taken_seconds: int = 0) -> QuizAttempt:
    questions = db.query(Question).filter(Question.quiz_id == quiz_id).all()
    if not questions:
        raise ValueError("Quiz has no questions")

    correct = 0
    total = 0
    for q in questions:
        total += q.marks
        user_ans = (answers.get(q.id) or "").strip()
        expected = (q.correct_answer or "").strip()
        is_correct = user_ans.lower() == expected.lower()
        if q.question_type in ("MCQ", "True/False") and q.options:
            idx = _option_index(q.options, user_ans)
            if idx is not None and q.options[idx] == expected:
                is_correct = True
        if is_correct:
            correct += 1
        db.add(
            QuizAnswer(
                attempt_id=None,  # set after attempt created
                question_id=q.id,
                user_answer=user_ans,
                is_correct=is_correct,
                topic=q.topic or "",
            )
        )
    # NOTE: attempt_id is filled below by re-creating answers properly.
    # Simpler: create attempt first, then answers.
    db.rollback()

    # Recreate cleanly
    questions = db.query(Question).filter(Question.quiz_id == quiz_id).all()
    correct = 0
    for q in questions:
        user_ans = (answers.get(q.id) or "").strip()
        expected = (q.correct_answer or "").strip()
        is_correct = user_ans.lower() == expected.lower()
        if q.question_type in ("MCQ", "True/False") and q.options:
            idx = _option_index(q.options, user_ans)
            if idx is not None and q.options[idx] == expected:
                is_correct = True
        if is_correct:
            correct += 1

    total_marks = sum(q.marks for q in questions)
    percentage = (correct / len(questions) * 100) if questions else 0
    attempt = QuizAttempt(
        user_id=user_id,
        quiz_id=quiz_id,
        score=correct,
        total=len(questions),
        correct=correct,
        incorrect=len(questions) - correct,
        percentage=round(percentage, 1),
        time_taken_seconds=time_taken_seconds,
    )
    db.add(attempt)
    db.flush()

    for q in questions:
        user_ans = (answers.get(q.id) or "").strip()
        expected = (q.correct_answer or "").strip()
        is_correct = user_ans.lower() == expected.lower()
        if q.question_type in ("MCQ", "True/False") and q.options:
            idx = _option_index(q.options, user_ans)
            if idx is not None and q.options[idx] == expected:
                is_correct = True
        db.add(
            QuizAnswer(
                attempt_id=attempt.id,
                question_id=q.id,
                user_answer=user_ans,
                is_correct=is_correct,
                topic=q.topic or "",
            )
        )
    db.commit()
    db.refresh(attempt)
    return attempt


def _option_index(options: list[str], value: str) -> Optional[int]:
    v = value.strip().lower()
    if not v:
        return None
    for i, opt in enumerate(options):
        if str(opt).strip().lower() == v:
            return i
    # letter form: "A" -> index 0
    if len(v) == 1 and "a" <= v <= "z":
        return ord(v) - ord("a")
    return None


def build_result_payload(db: Session, attempt: QuizAttempt) -> dict:
    results = []
    for ans in attempt.answers:
        q = ans.question
        results.append(
            {
                "question_id": q.id,
                "question": q.text,
                "user_answer": ans.user_answer,
                "correct_answer": q.correct_answer,
                "is_correct": ans.is_correct,
                "topic": ans.topic or q.topic or "",
                "explanation": q.explanation or "",
            }
        )
    return {
        "id": attempt.id,
        "quiz_id": attempt.quiz_id,
        "score": attempt.score,
        "total": attempt.total,
        "correct": attempt.correct,
        "incorrect": attempt.incorrect,
        "percentage": attempt.percentage,
        "time_taken_seconds": attempt.time_taken_seconds,
        "status": attempt.status,
        "created_at": attempt.created_at,
        "results": results,
    }
