"""Runs the tests on PostgreSQL when TEST_DATABASE_URL is set, otherwise on SQLite.

Every test starts with empty tables, so never point this at a database you need.
"""
import os

import sqlalchemy

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
real_create_engine = sqlalchemy.create_engine
last_engine = None


def create_test_engine(url, **options):
    """Replace the in-memory SQLite database of each test with an empty PostgreSQL one."""
    global last_engine
    if url != "sqlite://":
        return real_create_engine(url, **options)

    from app.database import Base

    if last_engine is not None:
        last_engine.dispose()
    last_engine = real_create_engine(TEST_DATABASE_URL)
    Base.metadata.drop_all(last_engine)
    return last_engine


if TEST_DATABASE_URL:
    if not TEST_DATABASE_URL.endswith("_test"):
        raise RuntimeError("TEST_DATABASE_URL must be a database whose name ends with _test")
    sqlalchemy.create_engine = create_test_engine


def pytest_report_header():
    return f"database: {'PostgreSQL' if TEST_DATABASE_URL else 'SQLite'}"