import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

ROOT = Path(__file__).resolve().parents[3]


class Base(DeclarativeBase):
    pass


def make_engine(url: str | None = None):
    database_url = url or os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'data' / 'msft.db'}")
    if not database_url.startswith("sqlite:"):
        raise ValueError("Phase 1 supports SQLite only")
    engine = create_engine(database_url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def make_session_factory(engine):
    return sessionmaker(engine, expire_on_commit=False)
