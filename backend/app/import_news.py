"""Load data/news.csv into the database: python -m app.import_news

Run "python -m app.import_seed" first, because articles point to the conflicts
and countries. Safe to run again: existing articles are updated, not duplicated.
"""
import csv
from datetime import date

from sqlalchemy.orm import Session

from app.conflict_models import Conflict, Country
from app.database import Base, SessionLocal, engine
from app.import_seed import DATA_DIR
from app.news_models import Article


def make_article(row: dict, db: Session) -> Article:
    name = row["article_id"]
    # Global Voices is licensed CC BY, so the author must always be shown.
    if row["publisher"] == "Global Voices" and not row["author"]:
        raise ValueError(f"{name}: Global Voices articles need an author")
    if not row["url"].startswith("https://"):
        raise ValueError(f"{name}: the link must start with https://")
    if db.get(Conflict, row["conflict_id"]) is None:
        raise ValueError(f"{name}: conflict not found. Run app.import_seed first")
    countries = [db.get(Country, iso3) for iso3 in row["countries"].split(";")]
    if None in countries:
        raise ValueError(f"{name}: unknown country in {row['countries']}")
    return Article(
        id=name,
        conflict_id=row["conflict_id"],
        headline=row["headline"],
        publisher=row["publisher"],
        author=row["author"] or None,
        published_on=date.fromisoformat(row["published_on"]),
        url=row["url"],
        countries=countries,
    )


def import_news(db: Session) -> int:
    """Import every article and return how many there are."""
    with open(DATA_DIR / "news.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        db.merge(make_article(row, db))
    db.commit()
    return len(rows)


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        print(f"Imported {import_news(session)} articles")