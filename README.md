# Vimarsh — UPSC/GPSC Answer Writing Evaluator

Upload a handwritten answer (PDF or image) and get a structured, UPSC-style
evaluation: parameter-wise scores, missing points, structural feedback, and
actionable suggestions — with reference material researched live from the web.

## How it works

A deterministic 5-step pipeline; each model step runs through the
**Claude Agent SDK** (which drives Claude Code under the hood, so it uses your
existing Claude Code login — e.g. a Claude Pro subscription — no API key
needed for personal use):

1. **Ingest** — upload saved to a per-run dir under `app/runs/`
2. **Transcription** — Claude reads the handwriting via the `Read` tool (vision)
3. **Reference retrieval** *(agentic)* — Claude searches the web for how top
   sources/coaching institutes cover the topic; returns a paraphrased brief
4. **Evaluation** — your rubric (`app/prompts/rubric.md`) as system prompt →
   structured JSON scores
5. **Summary** — rendered as a report page

## Prerequisites

- Python 3.10+
- [Claude Code](https://claude.com/claude-code) installed and logged in
  (Pro/Max subscription or API key)

## Setup & run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000, upload your answer, wait a few minutes.

Per-run artifacts (transcript, reference brief, evaluation JSON) are saved
under `app/runs/<run_id>/`.

## Configuration

Environment variables (all optional):

| Variable | Default | Purpose |
|---|---|---|
| `TRANSCRIBE_MODEL` | `sonnet` | Model for handwriting transcription |
| `RETRIEVE_MODEL` | `sonnet` | Model for web reference research |
| `EVALUATE_MODEL` | `sonnet` | Model for rubric evaluation (`opus` for stronger judgment) |
| `MAX_UPLOAD_BYTES` | 25 MB | Upload size limit |

Edit `app/prompts/rubric.md` to change the evaluation criteria — that file is
the evaluator's system prompt.

## Notes & roadmap

- **v1 is a personal, single-user local tool.** Anthropic's terms do not allow
  offering claude.ai login/rate limits to third-party users; a multi-user
  version must use API-key authentication.
- Planned: user-uploaded knowledge base (vector DB) as a second reference
  source alongside web search; per-task model/subscription selection.
