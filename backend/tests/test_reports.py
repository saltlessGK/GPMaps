"""Report and moderation tests for 3.5 (GPM-26, objective O4)."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.import_seed import import_seed
from app.main import app
from app.models import User, utc_now
from app.report_models import StatusChange

API = "/api/v1"
REPORT = {
    "conflict_id": "russia-ukraine",
    "place_id": "kyiv",
    "observed_on": "2025-12-10",
    "title": "Bridge closed",
    "body": "The road bridge is closed to civilians.",
}


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        import_seed(session)
        app.dependency_overrides[get_db] = lambda: session
        yield session
    app.dependency_overrides.clear()


def new_client():
    return TestClient(app, base_url="https://testserver")


def logged_in(name):
    client = new_client()
    account = {"email": f"{name}@example.com", "display_name": name, "password": "password123"}
    assert client.post(f"{API}/auth/register", json=account).status_code == 201
    assert client.post(f"{API}/auth/login", json=account).status_code == 200
    return client


@pytest.fixture
def visitor(db):
    return new_client()


@pytest.fixture
def user(db):
    return logged_in("reporter")


@pytest.fixture
def moderator(db):
    client = logged_in("moderator")
    db.scalar(select(User).where(User.display_name == "moderator")).role = "moderator"
    db.commit()
    return client


def submit(client, **changes):
    response = client.post(f"{API}/reports", json={**REPORT, **changes})
    assert response.status_code == 201
    return response.json()


def move(client, report_id, old, new, reason="Checked against two sources", **extra):
    body = {"expected_status": old, "status": new, "reason": reason, **extra}
    return client.patch(f"{API}/reports/{report_id}/status", json=body)


def test_ten_reports_all_start_unverified_and_outside_the_event_layer(user, visitor):
    for number in range(10):
        assert submit(user, title=f"Test report {number}")["status"] == "submitted"
    labels = [report["label"] for report in visitor.get(f"{API}/reports").json()]
    assert labels == ["Unverified"] * 10
    assert len(visitor.get(f"{API}/events").json()["features"]) == 30


def test_user_cannot_choose_the_status(user):
    assert submit(user, status="verified")["status"] == "submitted"


def test_visitor_cannot_submit(visitor):
    assert visitor.post(f"{API}/reports", json=REPORT).status_code == 401


def test_only_moderators_can_review(user, visitor):
    report_id = submit(user)["id"]
    for client, expected in ((visitor, 401), (user, 403)):
        assert client.get(f"{API}/moderation/reports").status_code == expected
        assert move(client, report_id, "submitted", "under_review").status_code == expected


def test_verifying_records_moderator_and_reason(user, moderator, visitor):
    report_id = submit(user)["id"]
    assert move(moderator, report_id, "submitted", "under_review").status_code == 200
    result = move(moderator, report_id, "under_review", "verified", event_id="RU-UA-01").json()
    assert [row["to_status"] for row in result["history"]] == ["under_review", "verified"]
    assert all(row["moderator"] == "moderator" and row["reason"] for row in result["history"])
    public = visitor.get(f"{API}/reports").json()[0]
    assert public["label"] == "Verified" and public["event_id"] == "RU-UA-01"


def test_rejected_report_is_hidden_but_reporter_sees_the_reason(user, moderator, visitor):
    report_id = submit(user)["id"]
    move(moderator, report_id, "submitted", "under_review")
    move(moderator, report_id, "under_review", "rejected", reason="No source found")
    assert visitor.get(f"{API}/reports").json() == []
    mine = user.get(f"{API}/reports/mine").json()[0]
    assert mine["status"] == "rejected" and mine["history"][-1]["reason"] == "No source found"


@pytest.mark.parametrize("reason", ["", "     "])
def test_reason_is_required(user, moderator, db, reason):
    report_id = submit(user)["id"]
    assert move(moderator, report_id, "submitted", "under_review", reason).status_code == 422
    assert db.scalar(select(func.count()).select_from(StatusChange)) == 0


def test_steps_cannot_be_skipped(user, moderator):
    report_id = submit(user)["id"]
    assert move(moderator, report_id, "submitted", "verified").status_code == 409


def test_second_moderator_cannot_overwrite_the_first(user, moderator):
    report_id = submit(user)["id"]
    assert move(moderator, report_id, "submitted", "under_review").status_code == 200
    assert move(moderator, report_id, "submitted", "under_review").status_code == 409


def test_event_must_belong_to_the_same_conflict(user, moderator):
    report_id = submit(user)["id"]
    move(moderator, report_id, "submitted", "under_review")
    response = move(moderator, report_id, "under_review", "verified", event_id="MM-01")
    assert response.status_code == 422


def test_public_list_does_not_reveal_the_reporter(user, visitor):
    submit(user)
    assert "reporter" not in visitor.get(f"{API}/reports").text


@pytest.mark.parametrize(
    "changes",
    [
        {"place_id": "yangon"},  # a city of another conflict
        {"conflict_id": "unknown"},
        {"observed_on": str(utc_now().date() + timedelta(days=2))},
    ],
)
def test_wrong_input_is_rejected(user, changes):
    assert user.post(f"{API}/reports", json={**REPORT, **changes}).status_code == 422