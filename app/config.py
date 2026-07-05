"""Application configuration.

Values can be overridden via environment variables (e.g. in a .env you export
before launching). Models default to `sonnet` for reliability under a Claude
Pro plan; set EVALUATE_MODEL=opus if your plan/limits allow a stronger model
for the (most important) evaluation step.
"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "runs"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
PROMPTS_DIR = BASE_DIR / "prompts"

# Per-step model selection (Claude Code aliases: sonnet | opus | haiku).
# This is the seam for the future "let users pick models per task" feature.
TRANSCRIBE_MODEL = os.getenv("TRANSCRIBE_MODEL", "sonnet")
RETRIEVE_MODEL = os.getenv("RETRIEVE_MODEL", "sonnet")
EVALUATE_MODEL = os.getenv("EVALUATE_MODEL", "sonnet")

# Accepted upload types (the Agent SDK `Read` tool reads images and PDFs).
ALLOWED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))  # 25 MB

RUBRIC_PATH = PROMPTS_DIR / "rubric.md"


def load_rubric() -> str:
    """The evaluation system prompt. Edit app/prompts/rubric.md to tune it."""
    return RUBRIC_PATH.read_text(encoding="utf-8")
