"""SQLAlchemy engine and session factory. DATABASE_URL selects the backend:
Postgres in production (Render), SQLite fallback for local dev/tests."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def _normalize_url(database_url: str) -> str:
    # Render (and some other hosts) emit the legacy "postgres://" scheme,
    # which SQLAlchemy 2.0 no longer accepts.
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql://", 1)
    return database_url


def get_engine(database_url: str):
    database_url = _normalize_url(database_url)
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./paimana_dev.db")
engine = get_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
