"""Step 2 — Transcription: handwritten answer image/PDF -> text.

Uses the Agent SDK `Read` tool, which reads images and PDFs with vision, so no
separate OCR engine or pdf2image conversion is needed.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.agent.runner import run_query

_PROMPT = """Read the file `{filename}` in the current directory. It contains a
handwritten exam answer (UPSC/GPSC mains practice), possibly spanning multiple
pages.
{topic_hint}
Transcribe it faithfully into text. Rules:
- Preserve the original structure: headings, numbering, bullet points, paragraphs.
- If the question is written at the top, transcribe it first on a line starting
  with "QUESTION:".
- Describe any diagrams, flowcharts, maps, or tables in square brackets, e.g.
  [Diagram: flowchart showing separation of powers between three organs].
- Mark words you cannot read as [illegible].
- Do NOT correct, improve, summarize, or omit anything — transcribe exactly
  what is written, including mistakes.
- For a multi-page PDF, transcribe every page in order; separate pages with a
  line "--- Page N ---".

Respond with ONLY the transcription, nothing else."""


def _topic_hint(topic: Optional[str]) -> str:
    if topic and topic.strip():
        return (
            f"\nThe user says this answer addresses: \"{topic.strip()}\". Use that "
            "to disambiguate hard-to-read words, but still transcribe only what is "
            "actually written.\n"
        )
    return ""


async def transcribe(
    file_path: Path, *, model: str, topic: Optional[str] = None
) -> str:
    transcript = await run_query(
        _PROMPT.format(filename=file_path.name, topic_hint=_topic_hint(topic)),
        allowed_tools=["Read"],
        model=model,
        cwd=str(file_path.parent),
    )
    if not transcript:
        raise RuntimeError("Transcription returned no text.")
    return transcript
