"""Structured shapes for the evaluation result rendered in the UI."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ScoreItem(BaseModel):
    name: str
    score: float
    max_score: float = 10
    comment: str = ""


class EvaluationResult(BaseModel):
    question: Optional[str] = None
    overall_score: float = 0
    max_score: float = 10
    verdict: str = ""  # one-line summary of quality
    parameters: List[ScoreItem] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    missing_points: List[str] = Field(default_factory=list)
    structural_feedback: str = ""
    comparison_notes: str = ""
    actionable_suggestions: List[str] = Field(default_factory=list)
