"""SQLAlchemy engine and session factory. DATABASE_URL selects the backend:
Postgres in production (Render), SQLite fallback for local dev/tests."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def get_engine(database_url: str):
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./paimana_dev.db")
engine = get_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
