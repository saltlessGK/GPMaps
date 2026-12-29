"""Community tables for 3.5: user reports and their status history.

Reports are kept apart from the events table, so an unverified report can never
appear in the verified event layer (objective O4).
"""
import datetime as dt
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models import BigIntId, User, utc_now

ReportStatus = Enum("submitted", "under_review", "verified", "rejected", name="report_status")


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("event_id IS NULL OR status = 'verified'", name="only_verified_linked"),
    )

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True)
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    conflict_id: Mapped[str] = mapped_column(ForeignKey("conflicts.id"), index=True)
    place_id: Mapped[str] = mapped_column(Text)  # a key of PLACES
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    observed_on: Mapped[dt.date]
    status: Mapped[str] = mapped_column(ReportStatus, default="submitted")
    event_id: Mapped[Optional[str]] = mapped_column(ForeignKey("events.id"))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    reporter: Mapped[User] = relationship()
    history: Mapped[list["StatusChange"]] = relationship(order_by="StatusChange.id")


class StatusChange(Base):
    """One row for every status change: who, when, and why."""

    __tablename__ = "report_status_history"

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    from_status: Mapped[str] = mapped_column(ReportStatus)
    to_status: Mapped[str] = mapped_column(ReportStatus)
    moderator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(Text)
    changed_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    moderator: Mapped[User] = relationship()