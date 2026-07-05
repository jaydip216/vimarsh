"""Chat-centric routes: one uploaded answer per chat, with follow-up Q&A.

- POST   /chats                -> create a chat, kick off the async pipeline
- GET    /chats/{id}           -> chat view (processing | done | error)
- GET    /chats/{id}/status    -> {status, stage} for polling
- POST   /chats/{id}/messages  -> follow-up turn, answered in the answer's context
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Optional

from fastapi import APIRouter, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app import db
from app.agent.runner import run_query
from app.auth import get_auth_status
from app.config import (
    FOLLOWUP_MODEL,
    TEMPLATES_DIR,
    load_followup_prompt,
    models_for,
)
from app.pipeline.ingest import save_upload
from app.pipeline.orchestrator import run_pipeline

logger = logging.getLogger("vimarsh")
router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Keep strong references to in-flight pipeline tasks so they aren't GC'd.
_TASKS: set[asyncio.Task] = set()


def _spawn(coro) -> None:
    task = asyncio.create_task(coro)
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)


def _title_from(topic: Optional[str], filename: Optional[str]) -> str:
    if topic and topic.strip():
        t = topic.strip()
        return t if len(t) <= 80 else t[:77] + "…"
    return (filename or "Untitled answer").rsplit("/", 1)[-1]


@router.post("/chats")
async def create_chat(
    request: Request,
    file: UploadFile,
    topic: str = Form(default=""),
):
    topic = (topic or "").strip() or None

    # Save upload into a per-run dir; run_id doubles as the chat id.
    chat_id, file_path = await save_upload(file, topic=topic)

    db.create_chat(chat_id, title=_title_from(topic, file.filename), topic=topic)

    # Pick models from the user's live subscription tier, then run in background.
    models = models_for(get_auth_status().subscription_type)
    logger.info("[%s] starting pipeline (models=%s)", chat_id, models)
    _spawn(run_pipeline(chat_id, file_path, topic=topic, models=models))

    return RedirectResponse(url=f"/chats/{chat_id}", status_code=303)


@router.get("/chats/{chat_id}/status")
async def chat_status(chat_id: str):
    chat = db.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return JSONResponse(
        {"status": chat["status"], "stage": chat["stage"], "error": chat["error"]}
    )


@router.get("/chats/{chat_id}", response_class=HTMLResponse)
async def view_chat(request: Request, chat_id: str):
    chat = db.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    evaluation = db.get_evaluation(chat_id) if chat["status"] == "done" else None
    return templates.TemplateResponse(
        request,
        "chat.html",
        {
            "auth": get_auth_status(),
            "chats": db.list_chats(),
            "chat": chat,
            "active_id": chat_id,
            "evaluation": evaluation,
            "messages": db.list_messages(chat_id),
        },
    )


@router.post("/chats/{chat_id}/messages")
async def post_message(chat_id: str, message: str = Form(...)):
    message = (message or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Empty message")

    chat = db.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    evaluation = db.get_evaluation(chat_id)
    if not evaluation:
        raise HTTPException(
            status_code=409, detail="Evaluation is not ready for this chat yet."
        )

    db.add_message(chat_id, "user", message)

    prior = db.list_messages(chat_id)
    reply = await run_query(
        _build_followup_prompt(evaluation, prior, message),
        allowed_tools=[],
        model=FOLLOWUP_MODEL,
        system_prompt=load_followup_prompt(),
    )
    reply = reply or "(no response)"
    db.add_message(chat_id, "assistant", reply)
    return JSONResponse({"role": "assistant", "content": reply})


def _build_followup_prompt(evaluation: dict, prior: list[dict], message: str) -> str:
    """Assemble the answer/evaluation context plus the running conversation."""
    history_lines = [
        f"{m['role'].upper()}: {m['content']}"
        for m in prior
        if not (m["role"] == "user" and m["content"] == message)
    ]
    history = "\n\n".join(history_lines)
    return f"""<candidate_answer_transcript>
{evaluation.get('transcript') or ''}
</candidate_answer_transcript>

<reference_brief>
{evaluation.get('reference_brief') or ''}
</reference_brief>

<evaluation_json>
{json.dumps(evaluation['result'], ensure_ascii=False, indent=2)}
</evaluation_json>

<conversation_so_far>
{history or '(none yet)'}
</conversation_so_far>

The candidate now asks:
{message}

Respond as the evaluator, using the context above."""
