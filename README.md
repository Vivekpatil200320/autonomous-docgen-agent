# Fluid AI Document Agent

An autonomous agent that takes a natural-language request, plans a set of tasks, executes each
one via an LLM call, and assembles the results into a polished .docx document.

## Architecture

request -> `planner.py` generates a `Plan` (list of tasks) -> `executor.py` generates a `Section`
per task (with retry + placeholder fallback on failure) -> `doc_builder.py` builds the .docx ->
`main.py` returns an `AgentResponse` containing the original request, the plan, a summary, and the
docx file path.

- `models.py` — Pydantic schemas shared across the pipeline
- `llm_client.py` — single wrapper around the Groq SDK (`call_llm`)
- `planner.py` — one LLM call, JSON-mode, produces the task plan
- `executor.py` — one LLM call per task; error handling & recovery (retry once, then placeholder)
- `doc_builder.py` — pure code, builds the Word document
- `main.py` — FastAPI app, single `POST /agent` route, orchestrates the pipeline

## Engineering Improvement: Error Handling & Recovery

**What was implemented:** in `executor.py`, each task's LLM call is wrapped in try/except. If the
call fails (API error, timeout, rate limit, malformed response), it's retried once with a shorter,
simplified prompt that drops the broader request context and just asks for the task name +
description. If that retry also fails, the task is not dropped and the request does not crash —
instead a clearly-labeled placeholder `Section` is inserted (e.g. `[Section generation failed after
2 attempts. Placeholder — manual follow-up needed for: ...]`), and the pipeline continues to the
next task.

**Why this one:** of the eight options, this is the one that changes what happens when the system
is under real-world conditions (flaky network, provider rate limits, a model choking on one
particular prompt) rather than when it's under ideal conditions. A single LLM call failing
shouldn't mean the user gets nothing — in a document with 4 sections, losing 1 to a transient
failure is a much better outcome than a 500 error and no document at all.

**How it improves the agent:** it converts a single point of failure (one bad LLM call) into a
graceful degradation (one weaker section, document still produced). It also makes failures visible
and inspectable — the placeholder text tells a human reviewer exactly what needs manual follow-up,
rather than silently omitting the section or crashing without explanation.

## Setup

```bash
cd fluid-ai-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then add your GROQ_API_KEY
```

## Run

```bash
uvicorn main:app --reload
```

## Example request

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Write a project proposal for migrating our internal wiki from Confluence to Notion"}'
```

The response includes the generated task list (`plan`), a `summary`, and `docx_path` pointing to
the generated file under `output/`.
