"""Application configuration.

Values can be overridden via environment variables (e.g. in a .env you export
before launching). Models are auto-selected from the detected claude.ai
subscription tier (see `app/auth.py`), with the per-step env vars below acting
as explicit overrides when set.
"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
RUNS_DIR = BASE_DIR / "runs"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "vimarsh.db"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
PROMPTS_DIR = BASE_DIR / "prompts"

# Per-step model overrides (Claude Code aliases: sonnet | opus | haiku).
# When set, these win over the tier-based defaults from `models_for()`. Leave
# unset to let the app pick per subscription tier.
TRANSCRIBE_MODEL = os.getenv("TRANSCRIBE_MODEL")
RETRIEVE_MODEL = os.getenv("RETRIEVE_MODEL")
EVALUATE_MODEL = os.getenv("EVALUATE_MODEL")
# Model used for the conversational follow-up turns (cheaper than evaluation).
FOLLOWUP_MODEL = os.getenv("FOLLOWUP_MODEL", "sonnet")

# Tier -> per-step model map. Pro/Max get Opus for the (most important)
# evaluation step; free tiers stay on Sonnet to respect tighter limits.
_MODELS_BY_TIER = {
    "max": {"transcribe": "sonnet", "retrieve": "sonnet", "evaluate": "opus"},
    "pro": {"transcribe": "sonnet", "retrieve": "sonnet", "evaluate": "opus"},
    "free": {"transcribe": "sonnet", "retrieve": "sonnet", "evaluate": "sonnet"},
}
_DEFAULT_MODELS = _MODELS_BY_TIER["pro"]


def models_for(subscription_type: str | None) -> dict[str, str]:
    """Per-step model map for a claude.ai subscription tier.

    Explicit `*_MODEL` env vars override the tier default for that step.
    Unknown/None tiers fall back to the Pro map.
    """
    base = dict(_MODELS_BY_TIER.get((subscription_type or "").lower(), _DEFAULT_MODELS))
    if TRANSCRIBE_MODEL:
        base["transcribe"] = TRANSCRIBE_MODEL
    if RETRIEVE_MODEL:
        base["retrieve"] = RETRIEVE_MODEL
    if EVALUATE_MODEL:
        base["evaluate"] = EVALUATE_MODEL
    return base


# Accepted upload types (the Agent SDK `Read` tool reads images and PDFs).
ALLOWED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))  # 25 MB

# Max size (bytes) of a single JSON message the Agent SDK will read from the
# Claude Code CLI over stdio. The SDK default is 1 MB, which a PDF/image `Read`
# easily exceeds because the CLI embeds base64 page images in one tool_result
# message — raise it so transcription of multi-page scans doesn't blow up.
AGENT_MAX_BUFFER_BYTES = int(os.getenv("AGENT_MAX_BUFFER_BYTES", str(64 * 1024 * 1024)))  # 64 MB

RUBRIC_PATH = PROMPTS_DIR / "rubric.md"
FOLLOWUP_PROMPT_PATH = PROMPTS_DIR / "followup.md"


def load_rubric() -> str:
    """The evaluation system prompt. Edit app/prompts/rubric.md to tune it."""
    return RUBRIC_PATH.read_text(encoding="utf-8")


def load_followup_prompt() -> str:
    """System prompt for conversational follow-up turns within a chat."""
    return FOLLOWUP_PROMPT_PATH.read_text(encoding="utf-8")
