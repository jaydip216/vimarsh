"""Vimarsh — UPSC/GPSC answer-writing evaluator.

Local, single-user, open-source. Runs entirely on the user's own claude.ai
subscription via the Claude Agent SDK (no API key). See README.md.

Run:  ./run.sh   (or: uvicorn app.main:app --reload)
Then open http://localhost:8000
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import db
from app.auth import get_auth_status
from app.config import RUNS_DIR, STATIC_DIR, TEMPLATES_DIR
from app.routes.chats import router as chats_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")

app = FastAPI(title="Vimarsh — Answer Writing Evaluator")

RUNS_DIR.mkdir(exist_ok=True)
STATIC_DIR.mkdir(exist_ok=True)
db.init_db()
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

app.include_router(chats_router)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    auth = get_auth_status()
    if not (auth.logged_in and auth.uses_claude_ai):
        return templates.TemplateResponse(request, "auth.html", {"auth": auth})
    # Logged-in landing: sidebar + "new evaluation" pane (chat=None).
    return templates.TemplateResponse(
        request,
        "chat.html",
        {
            "auth": auth,
            "chats": db.list_chats(),
            "chat": None,
            "active_id": None,
            "evaluation": None,
            "messages": [],
        },
    )


@app.get("/auth/status")
async def auth_status():
    """Live auth probe for the login page's "Re-check" button."""
    auth = get_auth_status()
    return JSONResponse(
        {
            "logged_in": auth.logged_in,
            "uses_claude_ai": auth.uses_claude_ai,
            "subscription_type": auth.subscription_type,
            "email": auth.email,
            "error": auth.error,
        }
    )
