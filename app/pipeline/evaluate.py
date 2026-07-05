"""Step 4 — Evaluation: rubric system prompt + transcript + references -> JSON."""
from __future__ import annotations

import json
import re
from typing import Optional

from app.agent.runner import run_query
from app.config import load_rubric
from app.models.schemas import EvaluationResult

_PROMPT = """Evaluate the following candidate answer.
{topic_block}
<candidate_answer_transcript>
{transcript}
</candidate_answer_transcript>

<reference_brief>
{references}
</reference_brief>
{memory_block}
Apply your evaluation parameters and rules, comparing the candidate's answer
against the reference brief. Respond with only the JSON object."""


def _topic_block(topic: Optional[str]) -> str:
    if topic and topic.strip():
        return f'\n<question>\n{topic.strip()}\n</question>\n'
    return ""


def _memory_block(memory_brief: Optional[str]) -> str:
    if memory_brief and memory_brief.strip():
        return (
            "\n<candidate_history>\n"
            f"{memory_brief.strip()}\n"
            "</candidate_history>\n"
        )
    return ""


def _extract_json(text: str) -> dict:
    """Parse the model output into a dict, tolerating code fences / stray prose."""
    text = text.strip()
    # Strip markdown code fences if present.
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    else:
        # Fall back to the outermost {...} span.
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


async def evaluate(
    transcript: str,
    references: str,
    *,
    model: str,
    topic: Optional[str] = None,
    memory_brief: Optional[str] = None,
) -> EvaluationResult:
    raw = await run_query(
        _PROMPT.format(
            transcript=transcript,
            references=references,
            topic_block=_topic_block(topic),
            memory_block=_memory_block(memory_brief),
        ),
        allowed_tools=[],
        model=model,
        system_prompt=load_rubric(),
    )
    if not raw:
        raise RuntimeError("Evaluation returned no text.")
    try:
        data = _extract_json(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"Evaluation output was not valid JSON: {exc}\n\n{raw[:2000]}")
    return EvaluationResult.model_validate(data)
