"""Database connection shared by the whole backend."""
import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# SQLite file for local development; set DATABASE_URL to use PostgreSQL,
# e.g. postgresql+psycopg://user:password@host/dbname
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./gpmaps_dev.db")

# Hosting services give postgres:// or postgresql://, but SQLAlchemy needs the driver name.
if DATABASE_URL.startswith(("postgres://", "postgresql://")):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL.split("://", 1)[1]

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
# pool_pre_ping reconnects if the database closed an idle connection.
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """Give each request its own database session and close it afterwards."""
    with SessionLocal() as db:
        yield db