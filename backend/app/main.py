"""GPMaps API entry point."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.auth import router as auth_router
from app.conflicts import router as conflicts_router
from app.database import Base, engine
from app.news import router as news_router
from app.reports import router as reports_router

ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:8000"
).split(",")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # to be replaced by Alembic migrations
    yield


app = FastAPI(title="GPMaps API", lifespan=lifespan)


@app.middleware("http")
async def check_origin(request: Request, call_next):
    """Block state-changing requests sent from other websites (CSRF)."""
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origin:
        if origin not in ALLOWED_ORIGINS:
            return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
    return await call_next(request)


app.include_router(auth_router)
app.include_router(conflicts_router)
app.include_router(reports_router)
app.include_router(news_router)