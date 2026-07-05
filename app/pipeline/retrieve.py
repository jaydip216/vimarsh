"""Step 3 — Reference retrieval (the one agentic step).

The agent decides its own web searches to gather how top sources / coaching
institutes approach the topic, then returns a paraphrased "ideal answer"
summary. Paraphrasing (not verbatim copying) keeps us clear of reproducing
copyrighted coaching material.

v2 seam: add a `retrieve_from_kb()` (vector-DB knowledge base) source here and
merge its output with the web summary without touching the rest of the pipeline.
"""
from __future__ import annotations

from typing import Optional

from app.agent.runner import run_query

_PROMPT = """You are researching reference material to evaluate a UPSC/GPSC mains
practice answer. Here is the candidate's transcribed answer (the question, if
identified, is on the "QUESTION:" line):

<answer_transcript>
{transcript}
</answer_transcript>
{topic_hint}
Task:
1. Identify the question/topic being answered.
2. Search the web (run as many searches as needed) for how authoritative
   sources approach this topic — top UPSC coaching institutes (Vision IAS,
   Drishti IAS, InsightsIAS, ForumIAS, etc.), standard references, PIB,
   government reports, committee recommendations.
3. From what you find, write a REFERENCE BRIEF in your own words (paraphrase —
   do not copy text verbatim) covering:
   - The question/topic as you identified it.
   - Key points an ideal answer must cover (facts, data, articles/acts,
     committees, examples, case studies).
   - The dimensions a top answer addresses (social/economic/political/ethical/
     environmental/administrative/legal/international, as applicable).
   - The ideal structure (what a strong intro, body, and conclusion contain).
   - Frequently cited keywords/reports/judgments for this topic.

If you cannot confidently identify the question, say so at the top and build
the brief from the answer's main theme instead.

Respond with ONLY the reference brief."""


def _topic_hint(topic: Optional[str]) -> str:
    if topic and topic.strip():
        return (
            f'\nThe user states the question/topic is: "{topic.strip()}". Treat '
            "this as authoritative when identifying what to research.\n"
        )
    return ""


async def retrieve_references(
    transcript: str, *, model: str, topic: Optional[str] = None
) -> str:
    brief = await run_query(
        _PROMPT.format(transcript=transcript, topic_hint=_topic_hint(topic)),
        allowed_tools=["WebSearch", "WebFetch"],
        model=model,
    )
    if not brief:
        raise RuntimeError("Reference retrieval returned no text.")
    return brief
