# Vimarsh — UPSC/GPSC Answer Writing Evaluator

A local, chat-style tool that evaluates your handwritten UPSC/GPSC answers.
Upload a handwritten answer (PDF or image), optionally type the question/topic,
and get a structured, UPSC-style evaluation: parameter-wise scores, missing
points, structural feedback, and actionable suggestions — with reference
material researched live from the web.

Vimarsh runs entirely on your machine and uses **your own Claude subscription**
(Claude Pro/Max via Claude Code) — **no API key, no extra cost, nothing
deployed**. You clone it, run it locally, and it talks to Claude through your
existing `claude` login.

## Features

- **Chat-style history** — each evaluation is its own chat; browse past ones in
  the sidebar anytime (stored locally in SQLite).
- **Live processing UX** — watch the pipeline move through *Transcribing →
  Researching → Evaluating* while it runs in the background.
- **Follow-up Q&A** — after an evaluation, ask questions about it (e.g. "why did
  I lose marks on structure?") and get answers in that answer's context.
- **Memory** — Vimarsh tracks your recurring strengths and weaknesses across
  evaluations and feeds them into future feedback to personalize it.
- **Tier-aware models** — picks stronger models when your subscription allows.

## How it works

A pipeline where each model step runs through the **Claude Agent SDK**, which
drives Claude Code under the hood and therefore uses your existing claude.ai
login (no API key set):

1. **Ingest** — upload saved to a per-run dir under `app/runs/`
2. **Transcription** — Claude reads the handwriting via vision
3. **Reference retrieval** *(agentic)* — Claude searches the web for how top
   sources/coaching institutes cover the topic; returns a paraphrased brief
4. **Evaluation** — your rubric (`app/prompts/rubric.md`) as system prompt,
   plus your recurring-pattern memory → structured JSON scores
5. **Follow-up** — ask questions about the evaluation in the same chat

## Prerequisites

- **Python 3.10+** (the Claude Agent SDK does not support 3.9 or older)
- [Claude Code](https://claude.com/claude-code) installed, with a
  **claude.ai** subscription (Pro or Max)

## Setup & run

**macOS / Linux:**

```bash
# 1. Clone
git clone <this-repo-url> && cd vimarsh

# 2. Set up (creates .venv, installs deps, checks your Claude login)
./setup.sh

# 3. Sign in to Claude Code (if setup says you're not signed in)
claude auth login

# 4. Start the app
./run.sh
```

**Windows (PowerShell):**

```powershell
# 1. Clone
git clone <this-repo-url> ; cd vimarsh

# 2. Set up (creates .venv, installs deps, checks your Claude login)
powershell -ExecutionPolicy Bypass -File .\setup.ps1

# 3. Sign in to Claude Code (if setup says you're not signed in)
claude auth login

# 4. Start the app
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Then open http://localhost:8000. If you're not signed in yet, the app shows a
sign-in page with instructions; run `claude auth login` and click *Re-check*.

Upload your answer (and optionally type the question), then watch it evaluate.

> Prefer [`uv`](https://docs.astral.sh/uv/)? You can skip `setup.sh` and run
> `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`.

Per-run artifacts (transcript, reference brief, evaluation JSON) are saved under
`app/runs/<run_id>/`; chats, evaluations, follow-ups, and memory live in
`app/data/vimarsh.db`.

## Model selection

Models are chosen automatically from your detected subscription tier:

| Step | Pro / Max | Free / fallback |
|---|---|---|
| Transcription | `sonnet` | `sonnet` |
| Reference research | `sonnet` | `sonnet` |
| Evaluation | `opus` | `sonnet` |

You can override any step with an environment variable (takes precedence over
the tier default):

| Variable | Purpose |
|---|---|
| `TRANSCRIBE_MODEL` | Model for handwriting transcription |
| `RETRIEVE_MODEL` | Model for web reference research |
| `EVALUATE_MODEL` | Model for rubric evaluation |
| `FOLLOWUP_MODEL` | Model for follow-up Q&A (default `sonnet`) |
| `MAX_UPLOAD_BYTES` | Upload size limit (default 25 MB) |

Edit `app/prompts/rubric.md` to change the evaluation criteria — that file is
the evaluator's system prompt.

## Notes & roadmap

- **v1 is a personal, single-user, local tool** authenticated with your own
  claude.ai subscription. It is not deployed and does not accept third-party
  logins.
- Planned for a later version: an API-key auth path (for those who prefer
  `platform.claude.com`), and a user-uploaded knowledge base (vector DB) as a
  second reference source alongside web search.
