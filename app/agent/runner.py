"""Thin wrapper around the Claude Agent SDK.

Every pipeline step calls `run_query()` with a tightly-scoped tool set. The SDK
drives Claude Code under the hood, so it uses whatever the local Claude Code is
logged in with (a Claude Pro/Max subscription for personal use, or an API key).

We isolate each run: `setting_sources=[]` so it does NOT load this repo's
`.claude/` settings or CLAUDE.md, and `permission_mode="bypassPermissions"` so
the pre-approved tools run without interactive prompts.
"""
from __future__ import annotations

from typing import Optional, Sequence

from claude_agent_sdk import ClaudeAgentOptions, query

from app.config import AGENT_MAX_BUFFER_BYTES


async def run_query(
    prompt: str,
    *,
    allowed_tools: Optional[Sequence[str]] = None,
    model: Optional[str] = None,
    system_prompt: Optional[str] = None,
    cwd: Optional[str] = None,
) -> str:
    """Run a single agent turn and return the final result text."""
    options_kwargs = {
        "allowed_tools": list(allowed_tools or []),
        "permission_mode": "bypassPermissions",
        "setting_sources": [],
        # PDF/image Reads produce large base64 tool_result messages that exceed
        # the SDK's 1 MB default stdio buffer; raise it (see config).
        "max_buffer_size": AGENT_MAX_BUFFER_BYTES,
    }
    if model:
        options_kwargs["model"] = model
    if system_prompt:
        options_kwargs["system_prompt"] = system_prompt
    if cwd:
        options_kwargs["cwd"] = cwd

    options = ClaudeAgentOptions(**options_kwargs)

    result_text = ""
    async for message in query(prompt=prompt, options=options):
        # The final ResultMessage carries the agent's text output in `.result`.
        result = getattr(message, "result", None)
        if isinstance(result, str) and result:
            result_text = result
    return result_text.strip()
