"""News tests for 3.3 (GPM-24)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.import_news import import_news
from app.import_seed import import_seed
from app.main import app

NEWS = "/api/v1/news"


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        import_seed(session)
        import_news(session)
        app.dependency_overrides[get_db] = lambda: session
        yield session
    app.dependency_overrides.clear()


@pytest.fixture
def client(db):
    return TestClient(app)


@pytest.mark.parametrize("conflict_id", ["russia-ukraine", "myanmar", "nagorno-karabakh-2020"])
def test_each_conflict_has_ten_articles_newest_first(client, conflict_id):
    articles = client.get(NEWS, params={"conflict_id": conflict_id}).json()
    dates = [article["published_on"] for article in articles]
    assert len(articles) == 10 and dates == sorted(dates, reverse=True)


def test_import_twice_does_not_duplicate(client, db):
    assert import_news(db) == 30
    assert len(client.get(NEWS).json()) == 30


def test_only_article_details_are_returned(client):
    assert set(client.get(NEWS).json()[0]) == {
        "id", "conflict_id", "headline", "publisher", "author",
        "published_on", "url", "countries",
    }


def test_global_voices_articles_always_have_an_author(client):
    articles = client.get(NEWS, params={"publisher": "Global Voices"}).json()
    assert len(articles) == 18 and all(article["author"] for article in articles)


def test_filter_by_country(client):
    articles = client.get(NEWS, params={"country": "mmr"}).json()
    assert len(articles) == 10
    assert all(article["countries"] == ["MMR"] for article in articles)


def test_two_publishers_can_be_compared_for_ukraine(client):
    articles = client.get(NEWS, params={"country": "UKR"}).json()
    assert {a["publisher"] for a in articles} == {"Global Voices", "VnExpress International"}