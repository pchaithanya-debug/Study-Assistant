from sqlalchemy.orm import Session

from ..models import User, CodingSession
from ..ai import get_ai_provider
from ..ai.prompts.coding import coding_prompt
from .gamification_service import add_xp


class CodingError(Exception):
    pass


LANGUAGES = ["python", "javascript", "java", "c", "cpp"]


def analyze(db: Session, user: User, language: str, code: str, problem: str, mode: str) -> dict:
    language = (language or "python").lower()
    if language == "c++":
        language = "cpp"
    if language not in LANGUAGES:
        language = "python"
    if not code.strip():
        raise CodingError("Code cannot be empty")

    provider = get_ai_provider()
    system, user_prompt = coding_prompt(language, problem, code, mode)
    try:
        response = provider.chat(system, user_prompt, max_tokens=2400)
    except Exception:
        response = (
            "The AI provider is currently unavailable. Please check your API key in Settings "
            "or start Ollama. Your code has been saved to your history so you can retry later."
        )

    session = CodingSession(
        user_id=user.id,
        language=language,
        code=code[:20000],
        problem=problem[:2000],
        analysis=response,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    add_xp(db, user, 5, "coding")
    db.commit()

    return {"response": response, "session_id": session.id}
