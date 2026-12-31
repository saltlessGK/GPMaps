"""Serves the built website from the same address as the API (when deployed).

Turned on with SERVE_FRONTEND=true, after "npm run build" has made frontend/dist.
"""
import mimetypes
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

# Some computers report these as plain text, and browsers then refuse to run them.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")

router = APIRouter(include_in_schema=False)


@router.get("/{path:path}")
def website(path: str):
    if path.startswith("api/"):
        raise HTTPException(404, "Not found")
    file = (DIST / path).resolve()
    if file.is_relative_to(DIST) and file.is_file():
        return FileResponse(file)
    # Pages such as /login exist only inside the website, so send index.html.
    return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})