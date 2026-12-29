"""3.2b Read API for the map, country pages and conflict pages. Open to visitors."""
from collections import defaultdict
from datetime import date
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select

from app.auth import Db
from app.conflict_models import Conflict, Country, Event, EventLink

router = APIRouter(prefix="/api/v1", tags=["conflicts"])


# ---------- Helpers that turn database rows into JSON ----------
def conflict_json(conflict: Conflict) -> dict:
    return {
        "id": conflict.id,
        "name": conflict.name,
        "summary": conflict.summary,
        "start_date": conflict.start_date,
        "end_date": conflict.end_date,
        "countries": sorted(country.iso3 for country in conflict.countries),
    }


def event_json(event: Event) -> dict:
    return {
        "id": event.id,
        "conflict_id": event.conflict_id,
        "country_iso3": event.country_iso3,
        "date": event.date,
        "location": event.location,
        "region": event.region,
        "latitude": event.latitude,
        "longitude": event.longitude,
        "actors": [event.actor_a, event.actor_b],
        "event_type": event.event_type,
        "deaths_best": event.deaths_best,
        "deaths_low": event.deaths_low,
        "deaths_high": event.deaths_high,
        "civilian_deaths": event.civilian_deaths,
        "summary": event.summary,
        "number_of_sources": event.number_of_sources,
        "example_source": event.example_source,
        "dataset_reference": event.dataset_reference,
        "verification_status": event.verification_status,
    }


def related_events(db: Db, event_ids: list[str]) -> dict[str, list[dict]]:
    """For each event, list the events linked to it in either direction."""
    links = db.scalars(
        select(EventLink).where(
            or_(
                EventLink.from_event_id.in_(event_ids),
                EventLink.to_event_id.in_(event_ids),
            )
        )
    )
    related = defaultdict(list)
    for link in links:
        for this, other in (
            (link.from_event_id, link.to_event_id),
            (link.to_event_id, link.from_event_id),
        ):
            related[this].append(
                {"event_id": other, "link_type": link.link_type, "reason": link.reason}
            )
    return related


def with_related(db: Db, events: list[Event]) -> list[dict]:
    related = related_events(db, [event.id for event in events])
    return [{**event_json(event), "related": related[event.id]} for event in events]


def find_or_404(db: Db, model, key: str):
    row = db.get(model, key)
    if row is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return row


def parse_bbox(bbox: str) -> list[float]:
    """Read "west,south,east,north" in decimal degrees."""
    try:
        west, south, east, north = [float(part) for part in bbox.split(",")]
    except ValueError:
        raise HTTPException(422, "bbox must be west,south,east,north") from None
    return [west, south, east, north]


# ---------- Countries ----------
@router.get("/countries")
def list_countries(db: Db):
    rows = db.execute(
        select(Country.iso3, Country.name, func.count(Event.id), func.max(Event.date))
        .outerjoin(Event, Event.country_iso3 == Country.iso3)
        .group_by(Country.iso3, Country.name)
        .order_by(Country.name)
    )
    return [
        {"iso3": iso3, "name": name, "event_count": count, "latest_event": latest}
        for iso3, name, count, latest in rows
    ]


@router.get("/countries/{iso3}")
def get_country(iso3: str, db: Db):
    country = find_or_404(db, Country, iso3.upper())
    events = db.scalars(
        select(Event)
        .where(Event.country_iso3 == country.iso3)
        .order_by(Event.date.desc())
        .limit(5)
    )
    return {
        "iso3": country.iso3,
        "name": country.name,
        "conflicts": [conflict_json(conflict) for conflict in country.conflicts],
        "recent_events": [event_json(event) for event in events],
    }


# ---------- Conflicts ----------
@router.get("/conflicts")
def list_conflicts(db: Db):
    conflicts = db.scalars(select(Conflict).order_by(Conflict.name))
    return [conflict_json(conflict) for conflict in conflicts]


@router.get("/conflicts/{conflict_id}")
def get_conflict(conflict_id: str, db: Db):
    return conflict_json(find_or_404(db, Conflict, conflict_id))


@router.get("/conflicts/{conflict_id}/events")
def get_timeline(conflict_id: str, db: Db):
    """Timeline: events in date order, each with its related events."""
    find_or_404(db, Conflict, conflict_id)
    events = db.scalars(
        select(Event).where(Event.conflict_id == conflict_id).order_by(Event.date, Event.id)
    ).all()
    return with_related(db, events)


# ---------- Events ----------
@router.get("/events")
def list_events_for_map(
    db: Db,
    conflict_id: Optional[str] = None,
    bbox: Optional[str] = None,
    date_from: Annotated[Optional[date], Query(alias="from")] = None,
    date_to: Annotated[Optional[date], Query(alias="to")] = None,
):
    """GeoJSON for MapLibre. GeoJSON puts longitude before latitude."""
    query = select(Event).order_by(Event.date, Event.id)
    if conflict_id:
        query = query.where(Event.conflict_id == conflict_id)
    if date_from:
        query = query.where(Event.date >= date_from)
    if date_to:
        query = query.where(Event.date <= date_to)
    if bbox:
        west, south, east, north = parse_bbox(bbox)
        query = query.where(
            Event.longitude.between(west, east), Event.latitude.between(south, north)
        )
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [event.longitude, event.latitude],
                },
                "properties": event_json(event),
            }
            for event in db.scalars(query)
        ],
    }


@router.get("/events/{event_id}")
def get_event(event_id: str, db: Db):
    return with_related(db, [find_or_404(db, Event, event_id)])[0]