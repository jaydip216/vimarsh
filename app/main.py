"""Vimarsh — UPSC/GPSC answer-writing evaluator (v1, personal use).

Run:  uvicorn app.main:app --reload
Then open http://localhost:8000
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import RUNS_DIR, STATIC_DIR, TEMPLATES_DIR
from app.routes.evaluate import router as evaluate_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")

app = FastAPI(title="Vimarsh — Answer Writing Evaluator")

RUNS_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

app.include_router(evaluate_router)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")
