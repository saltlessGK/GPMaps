"""Permission and login tests for 3.4 (GPM-25)."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import Moderator
from app.database import Base, get_db
from app.main import app
from app.models import LoginSession, User, utc_now

AUTH = "/api/v1/auth"
ACCOUNT = {"email": "duc@example.com", "display_name": "Duc", "password": "password123"}


# A moderator-only page that exists only in the tests.
@app.get("/test/moderator-only")
def moderator_only(user: Moderator):
    return {"ok": True}


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        yield session


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()


def register_and_login(client):
    assert client.post(f"{AUTH}/register", json=ACCOUNT).status_code == 201
    response = client.post(f"{AUTH}/login", json=ACCOUNT)
    assert response.status_code == 200
    return response


def test_register_hides_and_hashes_password(client, db):
    response = client.post(f"{AUTH}/register", json=ACCOUNT)
    assert response.status_code == 201
    assert "password" not in response.text
    assert db.scalar(select(User)).password_hash.startswith("$2b$")


def test_register_cannot_choose_moderator_role(client):
    response = client.post(f"{AUTH}/register", json={**ACCOUNT, "role": "moderator"})
    assert response.json()["role"] == "registered"


def test_same_email_in_capitals_is_rejected(client):
    client.post(f"{AUTH}/register", json=ACCOUNT)
    response = client.post(f"{AUTH}/register", json={**ACCOUNT, "email": "DUC@example.com"})
    assert response.status_code == 409


@pytest.mark.parametrize("password", ["short", "a" * 73])
def test_invalid_password_length_is_rejected(client, password):
    response = client.post(f"{AUTH}/register", json={**ACCOUNT, "password": password})
    assert response.status_code == 422


def test_wrong_password_and_unknown_email_look_the_same(client):
    client.post(f"{AUTH}/register", json=ACCOUNT)
    wrong = client.post(f"{AUTH}/login", json={**ACCOUNT, "password": "wrong-password"})
    unknown = client.post(f"{AUTH}/login", json={**ACCOUNT, "email": "nobody@example.com"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_login_cookie_is_protected(client):
    cookie = register_and_login(client).headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie


def test_logout_ends_the_session(client, db):
    register_and_login(client)
    assert client.get(f"{AUTH}/me").json()["email"] == ACCOUNT["email"]
    assert client.post(f"{AUTH}/logout").status_code == 204
    assert client.get(f"{AUTH}/me").status_code == 401
    assert db.scalar(select(LoginSession)) is None


def test_expired_session_is_rejected(client, db):
    register_and_login(client)
    db.scalar(select(LoginSession)).expires_at = utc_now() - timedelta(minutes=1)
    db.commit()
    assert client.get(f"{AUTH}/me").status_code == 401


def test_three_roles_on_a_moderator_only_page(client, db):
    assert client.get("/test/moderator-only").status_code == 401  # visitor
    register_and_login(client)
    assert client.get("/test/moderator-only").status_code == 403  # registered user
    db.scalar(select(User)).role = "moderator"
    db.commit()
    assert client.get("/test/moderator-only").status_code == 200  # moderator


def test_request_from_another_website_is_blocked(client):
    response = client.post(
        f"{AUTH}/login", json=ACCOUNT, headers={"Origin": "https://evil.example.com"}
    )
    assert response.status_code == 403