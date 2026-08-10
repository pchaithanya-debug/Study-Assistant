import random

from sqlalchemy.orm import Session

from ..models import (
    User, Quiz, Question, Subject, Topic, Document, QuizAttempt,
)
from ..ai import get_ai_provider
from ..ai.prompts.quiz import quiz_prompt_from_context
from ..ai.rule_provider import generate_quiz_from_text, enrich_context, _sentences, _keywords
from ..quiz.adaptive import adjust_difficulty, pick_weak_topics
from ..quiz.engine import score_quiz, build_result_payload
from ..analytics.weakness import update_topic_mastery
from ..services.gamification_service import add_xp, check_and_unlock, update_streak, notify


class QuizError(Exception):
    pass


def _get_doc_text(db, doc) -> str:
    from ..rag.retriever import retrieve
    chunks = retrieve(db, doc.user_id, _keywords(doc.original_name)[:2][0] if _keywords(doc.original_name) else "topic", k=50, document_id=doc.id)
    if chunks:
        return "\n\n".join(c["text"] for c, _ in chunks)
    from ..models import DocumentChunk
    c = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).order_by(DocumentChunk.chunk_index).all()
    return "\n\n".join(x.text for x in c)[:12000]


def generate_quiz(
    db: Session, user: User, *,
    subject_id: int | None = None,
    topic_id: int | None = None,
    document_id: int | None = None,
    source: str = "subject",
    question_count: int = 5,
    difficulty: str | None = None,
    question_type: str = "MCQ",
    duration_minutes: int = 10,
    topics: list[str] | None = None,
    title: str | None = None,
) -> Quiz:
    if question_count < 1 or question_count > 30:
        raise QuizError("Question count must be between 1 and 30")
    question_type = question_type if question_type in ("MCQ", "True/False", "Fill in the blank", "Short answer", "Mixed") else "MCQ"

    # ---- Build context ----
    context = ""
    doc = None
    subject = None
    topic = None
    final_topics = topics or []

    if document_id:
        doc = db.query(Document).filter(Document.id == document_id, Document.user_id == user.id).first()
        if not doc:
            raise QuizError("Document not found")
        context = _get_doc_text(db, doc)
        source = "document"
        final_topics = [doc.original_name]
        title = title or f"{doc.original_name} Quiz"
    elif topic_id:
        topic = db.query(Topic).filter(Topic.id == topic_id, Topic.user_id == user.id).first()
        if not topic:
            raise QuizError("Topic not found")
        subject = db.query(Subject).filter(Subject.id == topic.subject_id).first()
        context = _topic_text(db, user, topic)
        final_topics = [topic.name]
        title = title or f"{topic.name} Quiz"
    elif subject_id:
        subject = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == user.id).first()
        if not subject:
            raise QuizError("Subject not found")
        context = _subject_text(db, user, subject)
        title = title or f"{subject.name} Quiz"
    else:
        # all user's subjects
        subs = db.query(Subject).filter(Subject.user_id == user.id).all()
        context = _subjects_text(db, user, subs)
        title = title or "General Quiz"

    if source == "adaptive":
        difficulty = difficulty or adjust_difficulty(db, user.id, final_topics[0] if final_topics else None)
        weak = pick_weak_topics(db, user.id, subject_id)
        if weak and not final_topics:
            final_topics = weak
            context = _topics_text(db, user, weak)
            title = title or f"Adaptive Quiz: {', '.join(weak)}"
    else:
        difficulty = difficulty or "Medium"

    if not context.strip():
        raise QuizError("No study material available for this selection. Add topics or upload documents first.")

    # ---- Enrich thin contexts (no documents) with curated topic knowledge ----
    context = enrich_context(context, final_topics)

    # ---- Try AI generation ----
    questions = _ai_generate(context, question_count, difficulty, question_type, final_topics)
    if not questions:
        # ---- Rule-based fallback (real content from the user's material) ----
        questions = generate_quiz_from_text(context, question_count, difficulty, question_type)
    if not questions:
        raise QuizError("Could not generate questions from the available material.")

    quiz = Quiz(
        user_id=user.id,
        subject_id=subject.id if subject else None,
        topic_id=topic.id if topic else None,
        document_id=doc.id if doc else None,
        title=title or "Quiz",
        difficulty=difficulty,
        question_type=question_type,
        duration_minutes=duration_minutes,
        source=source,
    )
    db.add(quiz)
    db.flush()
    for i, q in enumerate(questions[:question_count]):
        db.add(
            Question(
                quiz_id=quiz.id,
                text=q["text"],
                question_type=q.get("question_type", question_type),
                difficulty=q.get("difficulty", difficulty),
                options=q.get("options") or [],
                correct_answer=q.get("correct_answer", ""),
                explanation=q.get("explanation", ""),
                topic=q.get("topic") or (final_topics[0] if final_topics else ""),
                marks=1,
            )
        )
    db.commit()
    db.refresh(quiz)
    return quiz


def _ai_generate(context: str, count: int, difficulty: str, qtype: str, topics: list[str]) -> list[dict]:
    provider = get_ai_provider()
    if provider.name == "mock":
        return []
    try:
        system, user_prompt = quiz_prompt_from_context(context[:8000], count, difficulty, qtype)
        data = provider.generate_json(system, user_prompt, "quiz")
        if not data or not isinstance(data.get("questions"), list):
            return []
        questions = []
        for q in data["questions"]:
            text = str(q.get("text", "")).strip()
            correct = str(q.get("correct_answer", "")).strip()
            if not text or not correct:
                continue
            opts = [str(o) for o in (q.get("options") or [])]
            if qtype in ("MCQ", "True/False") and opts:
                if correct not in opts:
                    # find by letter
                    if len(correct) == 1 and correct.upper() in "ABCDEFGH":
                        idx = ord(correct.upper()) - ord("A")
                        if idx < len(opts):
                            correct = opts[idx]
                    else:
                        continue
            questions.append(
                {
                    "text": text,
                    "question_type": q.get("question_type", qtype),
                    "difficulty": q.get("difficulty", difficulty),
                    "options": opts,
                    "correct_answer": correct,
                    "explanation": q.get("explanation", ""),
                    "topic": q.get("topic", topics[0] if topics else ""),
                }
            )
        return questions
    except Exception:
        return []


def _topic_text(db, user, topic: Topic) -> str:
    chunks = _doc_chunks_for(db, user.id, topic_id=topic.id)
    if chunks:
        return chunks
    return f"Topic: {topic.name}. Review your uploaded notes for this topic."


def _subject_text(db, user, subject: Subject) -> str:
    chunks = _doc_chunks_for(db, user.id, subject_id=subject.id)
    if chunks:
        return chunks
    topic_names = [t.name for t in db.query(Topic).filter(Topic.subject_id == subject.id).all()]
    return "Subject: " + subject.name + ". Topics: " + (", ".join(topic_names) or "review your notes.")


def _subjects_text(db, user, subs) -> str:
    parts = []
    for s in subs:
        chunks = _doc_chunks_for(db, user.id, subject_id=s.id)
        if chunks:
            parts.append(chunks)
        else:
            tn = [t.name for t in db.query(Topic).filter(Topic.subject_id == s.id).all()]
            parts.append("Subject: " + s.name + ". Topics: " + ", ".join(tn))
    return "\n\n".join(parts)


def _topics_text(db, user, topics: list[str]) -> str:
    parts = []
    for name in topics:
        topic = db.query(Topic).filter(Topic.user_id == user.id, Topic.name.ilike(name)).first()
        if topic:
            chunks = _doc_chunks_for(db, user.id, topic_id=topic.id)
            parts.append(chunks or f"Topic: {name}")
        else:
            parts.append(f"Topic: {name}")
    return "\n\n".join(parts)


def _doc_chunks_for(db, user_id: int, subject_id: int | None = None, topic_id: int | None = None) -> str:
    from ..models import DocumentChunk, Document
    q = db.query(DocumentChunk).filter(DocumentChunk.user_id == user_id)
    if topic_id:
        q = q.filter(DocumentChunk.topic_id == topic_id)
    elif subject_id:
        q = q.filter(DocumentChunk.subject_id == subject_id)
    chunks = q.order_by(DocumentChunk.document_id, DocumentChunk.chunk_index).limit(60).all()
    if not chunks:
        return ""
    return "\n\n".join(c.text for c in chunks)[:12000]


def submit_quiz(db: Session, user: User, quiz_id: int, answers: dict[int, str], time_taken_seconds: int = 0) -> dict:
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == user.id).first()
    if not quiz:
        raise QuizError("Quiz not found")
    attempt = score_quiz(db, user.id, quiz_id, answers, time_taken_seconds)
    payload = build_result_payload(db, attempt)

    # Gamification
    xp = max(10, int(attempt.percentage / 10) * 5)
    add_xp(db, user, xp, "quiz")
    update_streak(db, user)
    update_topic_mastery(db, user.id)
    check_and_unlock(db, user)
    db.commit()

    if attempt.percentage >= 99.5:
        notify(db, user.id, "Perfect Quiz!",
               f"You scored 100% on \"{quiz.title}\". +{xp} XP.", "achievement", "/achievements")
    else:
        notify(db, user.id, f"Quiz complete: {attempt.percentage:.0f}%",
               f"You scored {attempt.correct}/{attempt.total} on \"{quiz.title}\". +{xp} XP.", "quiz", "/quizzes")
    db.commit()
    return payload


def get_user_quizzes(db: Session, user: User) -> list[Quiz]:
    return db.query(Quiz).filter(Quiz.user_id == user.id).order_by(Quiz.created_at.desc()).all()


def get_user_quiz(db: Session, user: User, quiz_id: int) -> Quiz | None:
    return db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == user.id).first()


def quiz_summary(db: Session, quiz: Quiz) -> dict:
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.quiz_id == quiz.id, QuizAttempt.user_id == quiz.user_id)
        .order_by(QuizAttempt.created_at.desc())
        .all()
    )
    best = max((a.percentage for a in attempts), default=None)
    return {
        "id": quiz.id,
        "title": quiz.title,
        "difficulty": quiz.difficulty,
        "source": quiz.source,
        "question_count": len(quiz.questions),
        "best_score": best,
        "attempts": len(attempts),
        "created_at": quiz.created_at,
    }
