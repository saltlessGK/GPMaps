"""News table for 3.3. Only details about an article are stored, never its text."""
import datetime as dt
from typing import Optional

from sqlalchemy import Column, ForeignKey, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.conflict_models import Country
from app.database import Base

article_countries = Table(
    "article_countries",
    Base.metadata,
    Column("article_id", ForeignKey("articles.id"), primary_key=True),
    Column("country_iso3", ForeignKey("countries.iso3"), primary_key=True),
)


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[str] = mapped_column(Text, primary_key=True)  # e.g. "NEWS-RU-01"
    conflict_id: Mapped[str] = mapped_column(ForeignKey("conflicts.id"), index=True)
    headline: Mapped[str] = mapped_column(Text)
    publisher: Mapped[str] = mapped_column(Text)
    author: Mapped[Optional[str]] = mapped_column(Text)
    published_on: Mapped[dt.date]
    url: Mapped[str] = mapped_column(Text, unique=True)

    countries: Mapped[list[Country]] = relationship(secondary=article_countries)