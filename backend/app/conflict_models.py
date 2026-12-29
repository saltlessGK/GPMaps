"""Verified data tables for 3.2b: countries, conflicts, events and event links."""
import datetime as dt
from typing import Optional

from sqlalchemy import Column, ForeignKey, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# One conflict involves many countries, and one country can be in many conflicts.
conflict_countries = Table(
    "conflict_countries",
    Base.metadata,
    Column("conflict_id", ForeignKey("conflicts.id"), primary_key=True),
    Column("country_iso3", ForeignKey("countries.iso3"), primary_key=True),
)


class Country(Base):
    __tablename__ = "countries"

    iso3: Mapped[str] = mapped_column(Text, primary_key=True)  # e.g. "UKR"
    name: Mapped[str] = mapped_column(Text)

    conflicts: Mapped[list["Conflict"]] = relationship(
        secondary=conflict_countries, back_populates="countries"
    )


class Conflict(Base):
    __tablename__ = "conflicts"

    id: Mapped[str] = mapped_column(Text, primary_key=True)  # e.g. "russia-ukraine"
    name: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    start_date: Mapped[dt.date]
    end_date: Mapped[Optional[dt.date]]

    countries: Mapped[list[Country]] = relationship(
        secondary=conflict_countries, back_populates="conflicts"
    )


class Event(Base):
    """One verified event. Columns without Optional cannot be empty (objective O2)."""

    __tablename__ = "events"

    id: Mapped[str] = mapped_column(Text, primary_key=True)  # e.g. "RU-UA-01"
    ucdp_ged_id: Mapped[int] = mapped_column(unique=True)
    conflict_id: Mapped[str] = mapped_column(ForeignKey("conflicts.id"), index=True)
    country_iso3: Mapped[str] = mapped_column(ForeignKey("countries.iso3"), index=True)
    date: Mapped[dt.date]
    location: Mapped[str] = mapped_column(Text)
    region: Mapped[str] = mapped_column(Text)
    latitude: Mapped[float]
    longitude: Mapped[float]
    actor_a: Mapped[str] = mapped_column(Text)
    actor_b: Mapped[str] = mapped_column(Text)
    event_type: Mapped[str] = mapped_column(Text)
    deaths_best: Mapped[int]
    deaths_low: Mapped[int]
    deaths_high: Mapped[int]
    civilian_deaths: Mapped[int]
    number_of_sources: Mapped[int]
    example_source: Mapped[str] = mapped_column(Text)
    dataset_reference: Mapped[str] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)


class EventLink(Base):
    __tablename__ = "event_links"

    from_event_id: Mapped[str] = mapped_column(ForeignKey("events.id"), primary_key=True)
    to_event_id: Mapped[str] = mapped_column(ForeignKey("events.id"), primary_key=True)
    link_type: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)