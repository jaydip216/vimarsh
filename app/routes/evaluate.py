"""POST /evaluate — orchestrates the full pipeline for one uploaded answer."""
from __future__ import annotations

import json
import logging

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import TEMPLATES_DIR
from app.pipeline.evaluate import evaluate
from app.pipeline.ingest import save_upload
from app.pipeline.retrieve import retrieve_references
from app.pipeline.transcribe import transcribe

logger = logging.getLogger("vimarsh")
router = APIRouter()
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@router.post("/evaluate", response_class=HTMLResponse)
async def evaluate_answer(request: Request, file: UploadFile):
    # 1. Ingest
    run_id, file_path = await save_upload(file)
    logger.info("[%s] saved upload -> %s", run_id, file_path)

    try:
        # 2. Transcription (Claude vision via Read tool)
        transcript = await transcribe(file_path)
        logger.info("[%s] transcript: %d chars", run_id, len(transcript))
        (file_path.parent / "transcript.txt").write_text(transcript, encoding="utf-8")

        # 3. Reference retrieval (agentic: web search)
        references = await retrieve_references(transcript)
        logger.info("[%s] reference brief: %d chars", run_id, len(references))
        (file_path.parent / "references.md").write_text(references, encoding="utf-8")

        # 4. Evaluation (rubric system prompt -> structured JSON)
        result = await evaluate(transcript, references)
        (file_path.parent / "evaluation.json").write_text(
            json.dumps(result.model_dump(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except RuntimeError as exc:
        logger.exception("[%s] pipeline failed", run_id)
        raise HTTPException(status_code=502, detail=str(exc))

    # 5. Structured summary (render — no extra model call)
    return templates.TemplateResponse(
        request,
        "result.html",
        {
            "run_id": run_id,
            "result": result,
            "transcript": transcript,
            "references": references,
        },
    )
