"""Give a registered user the moderator role: python -m app.make_moderator EMAIL"""
import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User

if len(sys.argv) != 2:
    sys.exit("Usage: python -m app.make_moderator EMAIL")

with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == sys.argv[1].lower()))
    if user is None:
        sys.exit("No user with this email. Register first.")
    user.role = "moderator"
    db.commit()
    print(f"{user.email} is now a moderator")