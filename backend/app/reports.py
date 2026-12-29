"""3.5 User reports and the verification workflow."""
from datetime import date, timedelta
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select, update

from app.auth import CurrentUser, Db, Moderator
from app.conflict_models import Conflict, Event
from app.models import utc_now
from app.places import PLACES
from app.report_models import Report, StatusChange

router = APIRouter(prefix="/api/v1", tags=["reports"])

# The only moves a moderator can make. Verified and rejected are final.
ALLOWED_MOVES = {
    "submitted": ["under_review"],
    "under_review": ["verified", "rejected"],
    "verified": [],
    "rejected": [],
}

Status = Literal["submitted", "under_review", "verified", "rejected"]


def text(min_length: int, max_length: int):
    """Text with outer spaces removed, so a reason of only spaces is refused."""
    return StringConstraints(
        strip_whitespace=True, min_length=min_length, max_length=max_length
    )


# ---------- Request shapes ----------
class ReportIn(BaseModel):
    conflict_id: str
    place_id: str
    observed_on: date
    title: Annotated[str, text(5, 100)]
    body: Annotated[str, text(10, 2000)]


class StatusIn(BaseModel):
    expected_status: Status = Field(description="The status the moderator saw on screen")
    status: Status
    reason: Annotated[str, text(5, 500)]
    event_id: Optional[str] = Field(None, description="Only when verifying")


# ---------- Helpers that turn database rows into JSON ----------
def public_json(report: Report) -> dict:
    """What everyone can see. The reporter is never included."""
    name, _, latitude, longitude = PLACES[report.place_id]
    return {
        "id": report.id,
        "conflict_id": report.conflict_id,
        "place": name,
        "latitude": latitude,
        "longitude": longitude,
        "title": report.title,
        "body": report.body,
        "observed_on": report.observed_on,
        "label": "Verified" if report.status == "verified" else "Unverified",
        "event_id": report.event_id,
    }


def history_json(report: Report) -> list[dict]:
    return [
        {
            "from_status": change.from_status,
            "to_status": change.to_status,
            "reason": change.reason,
            "changed_at": change.changed_at,
        }
        for change in report.history
    ]


def own_json(report: Report) -> dict:
    """What the reporter sees: the exact status and the reasons."""
    return {
        **public_json(report),
        "label": report.status.replace("_", " ").capitalize(),
        "status": report.status,
        "history": history_json(report),
    }


def moderator_json(report: Report) -> dict:
    """What moderators see: also who reported and which moderator decided."""
    history = history_json(report)
    for row, change in zip(history, report.history):
        row["moderator"] = change.moderator.display_name
    return {**own_json(report), "reporter": report.reporter.display_name, "history": history}


# ---------- Visitors ----------
@router.get("/places")
def list_places(conflict_id: Optional[str] = None):
    """Cities for the report form."""
    return [
        {"id": place_id, "name": name, "conflict_id": conflict}
        for place_id, (name, conflict, _, _) in PLACES.items()
        if conflict_id in (None, conflict)
    ]


@router.get("/reports")
def list_public_reports(db: Db, conflict_id: Optional[str] = None):
    """Community layer of the map. Rejected reports are not shown."""
    query = select(Report).where(Report.status != "rejected").order_by(Report.id.desc())
    if conflict_id:
        query = query.where(Report.conflict_id == conflict_id)
    return [public_json(report) for report in db.scalars(query)]


# ---------- Logged-in users ----------
@router.post("/reports", status_code=201)
def submit_report(data: ReportIn, user: CurrentUser, db: Db):
    if db.get(Conflict, data.conflict_id) is None:
        raise HTTPException(422, "Unknown conflict")
    if data.place_id not in PLACES or PLACES[data.place_id][1] != data.conflict_id:
        raise HTTPException(422, "Choose a city from the list for this conflict")
    # One extra day, because the server uses UTC and Vietnam is 7 hours ahead.
    if data.observed_on > utc_now().date() + timedelta(days=1):
        raise HTTPException(422, "The date cannot be in the future")

    # The status is not accepted from the request: every report starts as submitted.
    report = Report(reporter_id=user.id, **data.model_dump())
    db.add(report)
    db.commit()
    return own_json(report)


@router.get("/reports/mine")
def list_my_reports(user: CurrentUser, db: Db):
    query = select(Report).where(Report.reporter_id == user.id).order_by(Report.id.desc())
    return [own_json(report) for report in db.scalars(query)]


# ---------- Moderators ----------
@router.get("/moderation/reports")
def list_review_queue(moderator: Moderator, db: Db, status: Optional[Status] = None):
    """Review queue, oldest first."""
    query = select(Report).order_by(Report.id)
    if status:
        query = query.where(Report.status == status)
    return [moderator_json(report) for report in db.scalars(query)]


@router.patch("/reports/{report_id}/status")
def change_status(report_id: int, data: StatusIn, moderator: Moderator, db: Db):
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(404, "Report not found")
    if data.status not in ALLOWED_MOVES[data.expected_status]:
        raise HTTPException(409, f"Cannot move from {data.expected_status} to {data.status}")
    if data.event_id:
        event = db.get(Event, data.event_id)
        if data.status != "verified":
            raise HTTPException(422, "Only verified reports can be linked to an event")
        if event is None or event.conflict_id != report.conflict_id:
            raise HTTPException(422, "Choose an event from the same conflict")

    # Changes the row only if the status is still the one the moderator saw, so two
    # moderators cannot overwrite each other.
    changed = db.execute(
        update(Report)
        .where(Report.id == report_id, Report.status == data.expected_status)
        .values(status=data.status, event_id=data.event_id)
    )
    if changed.rowcount == 0:
        db.rollback()
        raise HTTPException(409, "This report was already changed. Reload and try again")
    db.add(
        StatusChange(
            report_id=report_id,
            from_status=data.expected_status,
            to_status=data.status,
            moderator_id=moderator.id,
            reason=data.reason,
        )
    )
    db.commit()  # the new status and its history row are saved together
    return moderator_json(report)