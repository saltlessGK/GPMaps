"""Database connection shared by the whole backend."""
import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# SQLite file for local development; set DATABASE_URL to use PostgreSQL,
# e.g. postgresql+psycopg://user:password@host/dbname
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./gpmaps_dev.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """Give each request its own database session and close it afterwards."""
    with SessionLocal() as db:
        yield db