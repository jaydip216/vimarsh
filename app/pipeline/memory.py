"""Cross-evaluation memory — the recurring strength/weakness profile.

After each evaluation we fold its per-parameter scores into a persistent profile
(`memory_items`), deterministically (no extra model call). Before the next
evaluation we render that profile into a compact brief that is injected into the
rubric prompt's `<candidate_history>` block, so feedback can reference the
candidate's recurring patterns over time.

Thresholds: a parameter scored below `_WEAK_BELOW` is a weakness signal; at or
above `_STRONG_AT` it's a strength signal; the middle band is ignored.
"""
from __future__ import annotations

from typing import Any

from app import db

_WEAK_BELOW = 5.5
_STRONG_AT = 7.0
_MIN_OCCURRENCES_FOR_BRIEF = 2  # only surface patterns seen at least twice


def update_memory(result: dict[str, Any]) -> None:
    """Fold one evaluation's signals into the persistent profile."""
    for param in result.get("parameters", []) or []:
        name = (param.get("name") or "").strip()
        if not name:
            continue
        score = param.get("score")
        comment = (param.get("comment") or "").strip()
        try:
            score_val = float(score)
        except (TypeError, ValueError):
            continue

        if score_val < _WEAK_BELOW:
            db.upsert_memory_item(
                category=name,
                kind="weakness",
                statement=comment or f"Frequently weak on {name.lower()}.",
                score=score_val,
                example=None,
            )
        elif score_val >= _STRONG_AT:
            db.upsert_memory_item(
                category=name,
                kind="strength",
                statement=comment or f"Consistently strong on {name.lower()}.",
                score=score_val,
                example=None,
            )

    # Missing points are answer-specific; accumulate them as examples under a
    # single recurring "content coverage" weakness so patterns become visible.
    missing = [m.strip() for m in (result.get("missing_points") or []) if m.strip()]
    for m in missing[:3]:
        db.upsert_memory_item(
            category="Content coverage",
            kind="weakness",
            statement="Tends to leave out key expected points.",
            score=None,
            example=m,
        )


def build_memory_brief() -> str:
    """Render recurring patterns into a compact brief for the evaluate prompt.

    Returns "" when there isn't enough history yet, so the first evaluation runs
    without a (necessarily empty) history block.
    """
    items = db.list_memory_items()
    recurring = [i for i in items if i["occurrences"] >= _MIN_OCCURRENCES_FOR_BRIEF]
    if not recurring:
        return ""

    weaknesses = [i for i in recurring if i["kind"] == "weakness"]
    strengths = [i for i in recurring if i["kind"] == "strength"]

    lines: list[str] = [
        "This candidate has been evaluated before. Recurring patterns across "
        "their past answers:",
    ]

    def _fmt(item: dict[str, Any]) -> str:
        occ = item["occurrences"]
        avg = item.get("avg_score")
        avg_str = f", avg {avg:.1f}/10" if isinstance(avg, (int, float)) else ""
        line = f"- {item['category']} (seen {occ}×{avg_str}): {item['statement']}"
        if item.get("examples"):
            line += f" e.g. {item['examples'][-1]}"
        return line

    if weaknesses:
        lines.append("\nRecurring weaknesses:")
        lines.extend(_fmt(i) for i in weaknesses[:6])
    if strengths:
        lines.append("\nRecurring strengths:")
        lines.extend(_fmt(i) for i in strengths[:6])

    lines.append(
        "\nWhen these patterns show up again, call them out as recurring; when a "
        "past weakness has clearly improved, acknowledge the progress."
    )
    return "\n".join(lines)
