from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from ..core.config import settings


class Base(DeclarativeBase):
    pass


def _normalize_url(url: str) -> str:
    """Force the psycopg 3 dialect for Postgres so it matches requirements.txt.

    Render injects a plain ``postgres://`` connection string, which SQLAlchemy
    maps to psycopg2 by default; rewrite it to ``postgresql+psycopg://``.
    SQLite and other dialects are left untouched.
    """
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    if url.startswith("postgresql+psycopg2://"):
        return "postgresql+psycopg://" + url[len("postgresql+psycopg2://"):]
    return url


def _make_engine(url: str):
    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )
    return create_engine(url, pool_pre_ping=True)


engine = _make_engine(_normalize_url(settings.DATABASE_URL))

if _normalize_url(settings.DATABASE_URL).startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from .. import models  # noqa: F401  ensure models are registered

    Base.metadata.create_all(bind=engine)
