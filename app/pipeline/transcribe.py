"""Step 2 — Transcription: handwritten answer image/PDF -> text.

Uses the Agent SDK `Read` tool, which reads images and PDFs with vision, so no
separate OCR engine or pdf2image conversion is needed.
"""
from __future__ import annotations

from pathlib import Path

from app.agent.runner import run_query
from app.config import TRANSCRIBE_MODEL

_PROMPT = """Read the file `{filename}` in the current directory. It contains a
handwritten exam answer (UPSC/GPSC mains practice), possibly spanning multiple
pages.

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


async def transcribe(file_path: Path) -> str:
    transcript = await run_query(
        _PROMPT.format(filename=file_path.name),
        allowed_tools=["Read"],
        model=TRANSCRIBE_MODEL,
        cwd=str(file_path.parent),
    )
    if not transcript:
        raise RuntimeError("Transcription returned no text.")
    return transcript
