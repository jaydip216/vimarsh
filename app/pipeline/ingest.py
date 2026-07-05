"""Step 1 — Ingest: validate and store the uploaded answer file."""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.config import ALLOWED_SUFFIXES, MAX_UPLOAD_BYTES, RUNS_DIR


async def save_upload(
    upload: UploadFile, *, topic: str | None = None
) -> tuple[str, Path]:
    """Save the upload into a fresh per-run directory.

    Returns (run_id, saved_file_path). Raises HTTPException on invalid input.
    If a `topic` is supplied, it is written alongside as `topic.txt` for the
    per-run artifact trail.
    """
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix or 'unknown'}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_SUFFIXES))}",
        )

    data = await upload.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File too large ({len(data) // (1024 * 1024)} MB). "
            f"Max is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    run_id = uuid.uuid4().hex[:12]
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    file_path = run_dir / f"answer{suffix}"
    file_path.write_bytes(data)

    if topic and topic.strip():
        (run_dir / "topic.txt").write_text(topic.strip(), encoding="utf-8")

    return run_id, file_path
