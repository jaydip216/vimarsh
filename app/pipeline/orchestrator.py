"""Background pipeline runner: transcribe -> retrieve -> evaluate -> persist.

Launched as a tracked asyncio task from `POST /chats` so the request returns
immediately and the UI polls `chats.status`/`stage` for live progress. Each
stage updates the DB; artifacts are also written under the per-run dir for the
file-based trail the original tool produced.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from app import db
from app.pipeline.evaluate import evaluate
from app.pipeline.memory import build_memory_brief, update_memory
from app.pipeline.retrieve import retrieve_references
from app.pipeline.transcribe import transcribe

logger = logging.getLogger("vimarsh.orchestrator")


async def run_pipeline(
    chat_id: str,
    file_path: Path,
    *,
    topic: Optional[str],
    models: dict[str, str],
) -> None:
    """Run the full evaluation pipeline for one chat, updating DB state."""
    run_dir = file_path.parent
    try:
        # 2. Transcription
        db.set_chat_stage(chat_id, "transcribing")
        transcript = await transcribe(file_path, model=models["transcribe"], topic=topic)
        (run_dir / "transcript.txt").write_text(transcript, encoding="utf-8")
        logger.info("[%s] transcript: %d chars", chat_id, len(transcript))

        # 3. Reference retrieval (agentic web search)
        db.set_chat_stage(chat_id, "researching")
        references = await retrieve_references(
            transcript, model=models["retrieve"], topic=topic
        )
        (run_dir / "references.md").write_text(references, encoding="utf-8")
        logger.info("[%s] reference brief: %d chars", chat_id, len(references))

        # 4. Evaluation (rubric + memory brief -> structured JSON)
        db.set_chat_stage(chat_id, "evaluating")
        memory_brief = build_memory_brief()
        result = await evaluate(
            transcript,
            references,
            model=models["evaluate"],
            topic=topic,
            memory_brief=memory_brief,
        )
        result_dict = result.model_dump()
        (run_dir / "evaluation.json").write_text(
            json.dumps(result_dict, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Persist + fold into cross-evaluation memory.
        db.save_evaluation(
            chat_id,
            result=result_dict,
            transcript=transcript,
            reference_brief=references,
            run_dir=str(run_dir),
        )
        update_memory(result_dict)
        db.mark_chat_done(
            chat_id,
            question=result.question or topic,
            overall_score=result.overall_score,
        )
        logger.info("[%s] evaluation complete (%.1f)", chat_id, result.overall_score)
    except Exception as exc:  # noqa: BLE001 — surface any failure to the UI
        logger.exception("[%s] pipeline failed", chat_id)
        db.mark_chat_error(chat_id, str(exc))
