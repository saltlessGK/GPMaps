"""Import and API tests for 3.2b (GPM-40)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.conflict_models import Event, EventLink
from app.database import Base, get_db
from app.import_seed import import_seed
from app.main import app

API = "/api/v1"
CONFLICTS = ["russia-ukraine", "myanmar", "nagorno-karabakh-2020"]


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        import_seed(session)
        yield session


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_import_meets_o2_targets(db):
    assert db.scalar(select(func.count()).select_from(Event)) == 30
    assert db.scalar(select(func.count()).select_from(EventLink)) == 19


def test_import_twice_does_not_duplicate(db):
    assert import_seed(db) == (30, 19)
    assert db.scalar(select(func.count()).select_from(Event)) == 30


def test_countries_show_event_counts(client):
    countries = {c["iso3"]: c["event_count"] for c in client.get(f"{API}/countries").json()}
    assert countries == {"UKR": 10, "RUS": 0, "MMR": 10, "AZE": 10, "ARM": 0}


@pytest.mark.parametrize("iso3", ["UKR", "rus", "MMR", "AZE", "ARM"])
def test_every_country_leads_to_a_conflict(client, iso3):
    assert len(client.get(f"{API}/countries/{iso3}").json()["conflicts"]) == 1


@pytest.mark.parametrize("conflict_id", CONFLICTS)
def test_timeline_is_in_date_order_with_links(client, conflict_id):
    events = client.get(f"{API}/conflicts/{conflict_id}/events").json()
    dates = [event["date"] for event in events]
    assert len(events) == 10 and dates == sorted(dates)
    assert any(event["related"] for event in events)


def test_links_work_in_both_directions(client):
    first = client.get(f"{API}/events/RU-UA-01").json()
    second = client.get(f"{API}/events/RU-UA-02").json()
    assert "RU-UA-02" in [link["event_id"] for link in first["related"]]
    assert "RU-UA-01" in [link["event_id"] for link in second["related"]]


def test_map_events_are_geojson_and_can_be_filtered(client):
    everything = client.get(f"{API}/events").json()
    assert everything["type"] == "FeatureCollection" and len(everything["features"]) == 30

    in_ukraine = client.get(f"{API}/events", params={"bbox": "22,44,41,53"}).json()
    assert {f["properties"]["country_iso3"] for f in in_ukraine["features"]} == {"UKR"}
    assert len(in_ukraine["features"]) == 10

    year_2020 = client.get(f"{API}/events", params={"from": "2020-01-01", "to": "2020-12-31"})
    assert len(year_2020.json()["features"]) == 10


def test_unknown_items_and_bad_bbox_are_rejected(client):
    assert client.get(f"{API}/countries/XXX").status_code == 404
    assert client.get(f"{API}/conflicts/unknown").status_code == 404
    assert client.get(f"{API}/events/unknown").status_code == 404
    assert client.get(f"{API}/events", params={"bbox": "1,2,3"}).status_code == 422