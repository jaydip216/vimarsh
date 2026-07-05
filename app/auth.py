"""claude.ai authentication status + tier-based model selection.

Vimarsh runs entirely on the user's own claude.ai subscription: the Claude
Agent SDK spawns the bundled `claude` binary, which uses the login stored by
`claude auth login` (keychain / ~/.claude) when no ANTHROPIC_API_KEY is set.

We surface that login state to the UI (SOP step 3) and map the detected
subscription tier to per-step models (SOP step 4) via `config.models_for`.
"""
from __future__ import annotations

import json
import logging
import shutil
import subprocess
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("vimarsh.auth")


@dataclass
class AuthStatus:
    logged_in: bool
    auth_method: Optional[str] = None      # e.g. "claude.ai"
    subscription_type: Optional[str] = None  # e.g. "pro" | "max" | "free"
    email: Optional[str] = None
    error: Optional[str] = None            # populated when we can't determine status

    @property
    def uses_claude_ai(self) -> bool:
        return (self.auth_method or "").lower() == "claude.ai"


def get_auth_status() -> AuthStatus:
    """Probe `claude auth status --json`.

    Returns a best-effort AuthStatus. Missing CLI or a non-zero exit is treated
    as "not logged in" with an explanatory `error` for the UI to show.
    """
    if shutil.which("claude") is None:
        return AuthStatus(
            logged_in=False,
            error="The `claude` CLI was not found on your PATH. Install Claude "
            "Code, then run `claude auth login`.",
        )
    try:
        proc = subprocess.run(
            ["claude", "auth", "status", "--json"],
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        logger.warning("claude auth status failed: %s", exc)
        return AuthStatus(logged_in=False, error=f"Could not run `claude auth status`: {exc}")

    raw = (proc.stdout or "").strip()
    if not raw:
        return AuthStatus(
            logged_in=False,
            error=(proc.stderr or "").strip() or "No output from `claude auth status`.",
        )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return AuthStatus(logged_in=False, error=f"Unexpected auth output: {raw[:200]}")

    return AuthStatus(
        logged_in=bool(data.get("loggedIn")),
        auth_method=data.get("authMethod"),
        subscription_type=data.get("subscriptionType"),
        email=data.get("email"),
    )
