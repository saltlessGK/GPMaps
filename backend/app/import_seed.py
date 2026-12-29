"""Load the seed CSV files into the database: python -m app.import_seed

Safe to run again: existing rows are updated, not duplicated.
"""
import csv
from datetime import date
from pathlib import Path

from sqlalchemy.orm import Session

from app.conflict_models import Conflict, Country, Event, EventLink
from app.database import Base, SessionLocal, engine

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

COUNTRIES = {
    "UKR": "Ukraine",
    "RUS": "Russia",
    "MMR": "Myanmar",
    "AZE": "Azerbaijan",
    "ARM": "Armenia",
}

# "event_country" is the internationally recognised state where the events took place.
CONFLICTS = [
    {
        "file": "seed_russia_ukraine.csv",
        "event_country": "UKR",
        "countries": ["UKR", "RUS"],
        "id": "russia-ukraine",
        "name": "Russia-Ukraine war",
        "summary": "Full-scale war between Russia and Ukraine since 24 February 2022.",
        "start_date": date(2022, 2, 24),
        "end_date": None,
    },
    {
        "file": "seed_myanmar.csv",
        "event_country": "MMR",
        "countries": ["MMR"],
        "id": "myanmar",
        "name": "Myanmar civil conflict",
        "summary": "Armed conflict between the Myanmar military and several armed "
        "groups since the military takeover of 1 February 2021.",
        "start_date": date(2021, 2, 1),
        "end_date": None,
    },
    {
        "file": "seed_nagorno_karabakh_2020.csv",
        "event_country": "AZE",
        "countries": ["AZE", "ARM"],
        "id": "nagorno-karabakh-2020",
        "name": "2020 Nagorno-Karabakh war",
        "summary": "War from 27 September to 10 November 2020 over Nagorno-Karabakh, "
        "a region internationally recognised as part of Azerbaijan and at that time "
        "largely controlled by ethnic Armenian forces. Control changed again in 2023.",
        "start_date": date(2020, 9, 27),
        "end_date": date(2020, 11, 10),
    },
]

TEXT_FIELDS = [
    "location", "region", "actor_a", "actor_b", "event_type",
    "example_source", "dataset_reference", "verification_status",
]
NUMBER_FIELDS = [
    "ucdp_ged_id", "deaths_best", "deaths_low", "deaths_high",
    "civilian_deaths", "number_of_sources",
]


def read_csv(filename: str) -> list[dict]:
    with open(DATA_DIR / filename, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    for number, row in enumerate(rows, start=2):
        empty = [column for column, value in row.items() if not (value or "").strip()]
        if empty:
            raise ValueError(f"{filename}, line {number}: empty fields {empty}")
    return rows


def make_event(row: dict, conflict: dict) -> Event:
    return Event(
        id=row["event_id"],
        conflict_id=conflict["id"],
        country_iso3=conflict["event_country"],
        date=date.fromisoformat(row["date"]),
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        summary=row["event_summary"],
        **{field: row[field] for field in TEXT_FIELDS},
        **{field: int(row[field]) for field in NUMBER_FIELDS},
    )


def import_seed(db: Session) -> tuple[int, int]:
    """Import everything and return the number of events and links."""
    for iso3, name in COUNTRIES.items():
        db.merge(Country(iso3=iso3, name=name))
    db.flush()

    event_ids = set()
    for conflict in CONFLICTS:
        db.merge(
            Conflict(
                id=conflict["id"],
                name=conflict["name"],
                summary=conflict["summary"],
                start_date=conflict["start_date"],
                end_date=conflict["end_date"],
                countries=[db.get(Country, iso3) for iso3 in conflict["countries"]],
            )
        )
        db.flush()
        for row in read_csv(conflict["file"]):
            db.merge(make_event(row, conflict))
            event_ids.add(row["event_id"])
    db.flush()

    links = read_csv("event_links.csv")
    for row in links:
        for column in ("from_event_id", "to_event_id"):
            if row[column] not in event_ids:
                raise ValueError(f"Link {row['link_id']}: unknown event {row[column]}")
        db.merge(
            EventLink(
                from_event_id=row["from_event_id"],
                to_event_id=row["to_event_id"],
                link_type=row["link_type"],
                reason=row["reason"],
            )
        )
    db.commit()
    return len(event_ids), len(links)


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        events, links = import_seed(session)
    print(f"Imported {events} events and {links} links")