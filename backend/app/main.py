import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .core.config import settings
from .core.database import init_db
from .api import auth, users, dashboard, tutor, documents, quizzes, flashcards, planner, progress, coding, voice, gamification, notifications, search, timer
from .services.gamification_service import ensure_achievement_defs

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("studycompanion")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    from .core.database import SessionLocal
    with SessionLocal() as db:
        ensure_achievement_defs(db)
    logger.info("Database initialized")
    yield


app = FastAPI(
    title="AI Study Companion API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled error on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred. Please try again."},
    )


@app.get("/api/health")
def health():
    from .rag.embeddings import embeddings_available
    from .rag.vector_store import get_vector_store
    from .ai import get_ai_provider
    store = get_vector_store()
    provider = get_ai_provider()
    return {
        "status": "ok",
        "ai_provider": provider.name,
        "vector_store": store.mode,
        "embeddings": "sbert" if embeddings_available() else "hash-fallback",
    }


for r in [auth, users, dashboard, tutor, documents, quizzes, flashcards, planner,
          progress, coding, voice, gamification, notifications, search, timer]:
    app.include_router(r.router)
