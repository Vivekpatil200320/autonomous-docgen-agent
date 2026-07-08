# Autonomous DocGen Agent

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Groq](https://img.shields.io/badge/LLM-Groq%20%2F%20Llama%203.3-F55036)](https://groq.com/)
[![python-docx](https://img.shields.io/badge/Output-.docx-2B579A)](https://python-docx.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](#license)

A small autonomous agent that takes a single natural-language request, **plans its own task list**,
executes each task with a real LLM call, and assembles the results into a polished Word document —
all behind one API call.

No LangChain, no agent framework. Six files, ~240 lines, raw Python and the Groq SDK — the entire
control flow is readable top to bottom.

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Write a project proposal for migrating our internal wiki to Notion"}'
```

<img src="assets/sample-output.svg" alt="Sample /agent response and generated document" width="100%">

## Why this exists

Most "AI document generator" demos are a single prompt wrapped in a nice UI. This one instead
demonstrates the three things that actually make something an *agent* rather than a prompt:

- **It decides its own plan.** The number of sections, their names, and their order are generated
  by the LLM per-request — not a fixed template. A vague request and a precise one produce visibly
  different plans.
- **It makes real tool calls.** The model can invoke a live function (`get_reference_data`) to pull
  grounding data mid-generation, and decides *for itself*, per section, whether to bother.
- **It survives failure.** A single LLM call failing doesn't take down the whole request — see
  [Error Handling & Recovery](#engineering-improvement-error-handling--recovery) below.

## Architecture

```mermaid
flowchart LR
    A["POST /agent<br/>{request}"] --> B["planner.py<br/>generate_plan()"]
    B -->|"Plan (2–5 tasks)"| C["executor.py<br/>execute_plan()"]
    C -->|"one LLM call per task<br/>+ optional tool call"| D["doc_builder.py<br/>build_document()"]
    D -->|".docx"| E["main.py<br/>AgentResponse"]
    C -.->|"on 2x failure"| F["placeholder Section<br/>(no crash)"]
    F --> D

    style A fill:#5b5fc7,color:#fff
    style E fill:#5b5fc7,color:#fff
    style F fill:#e8674a,color:#fff
```

| File | Responsibility |
|---|---|
| `models.py` | Every Pydantic schema shared across the pipeline — the single source of truth for data shapes |
| `llm_client.py` | The only file that touches the Groq SDK. One function, `call_llm()`, handles plain text, JSON mode, *and* tool-calling round-trips |
| `planner.py` | One LLM call in JSON mode → validated `Plan`. Retries once with a stricter instruction if parsing fails |
| `executor.py` | One LLM call per task → `Section`. Owns the mandatory error-handling improvement and the reference-data tool |
| `doc_builder.py` | Pure Python, zero LLM calls — assembles the final `.docx` with `python-docx` |
| `main.py` | FastAPI app, single `POST /agent` route, thin orchestration only |

Data flows one direction — no circular imports, no shared mutable state.

## Engineering Improvement: Error Handling & Recovery

**What was implemented:** in `executor.py`, each task's LLM call is wrapped in try/except. If it
fails — API error, timeout, rate limit, malformed response — it's retried once with a shorter,
simplified prompt that drops the broader request context. If that retry also fails, the task isn't
dropped and the request doesn't crash: a clearly-labeled placeholder section is inserted instead
(`[Section generation failed after 2 attempts. Placeholder — manual follow-up needed for: ...]`),
and the pipeline continues to the next task.

**Why this one:** of the eight allowed options, this is the one that changes behavior under
*real-world* conditions rather than the happy path. A document with 4 sections losing 1 to a
transient failure is a far better outcome than a 500 and no document at all.

**How it improves the agent:** converts a single point of failure into graceful degradation, and
makes failures visible and actionable instead of silently swallowed or fatal.

## Bonus: real tool calling

Beyond the mandatory improvement, `executor.py` also gives the model a genuine function it can
invoke — `get_reference_data(topic)` — returning mock budget / timeline / risk / market benchmarks
(mock data, since this has no real backend). The model decides, per section, whether pulling in
that data would strengthen the content:

```
[tool call] get_reference_data({'topic': 'budget'})
[tool call] get_reference_data({'topic': 'timeline'})
```

Two of five sections called it in one real run; the other three didn't need it. That decision was
never scripted.

## Setup

```bash
git clone https://github.com/Vivekpatil200320/autonomous-docgen-agent.git
cd autonomous-docgen-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your free Groq API key
uvicorn main:app --reload
```

## Try it — two test cases

**A clean, well-specified request:**
```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Write a project proposal for migrating our internal wiki from Confluence to Notion, including timeline, budget, and risks"}'
```

**A deliberately ambiguous, conflicting one** — the agent has to make and state its own
assumptions rather than fail or ask for clarification:
```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "We need some kind of doc about the new thing for the client, make it sound good but also keep it short, and it needs both a fixed price AND hourly billing, oh and include next steps even though we havent decided what those are yet"}'
```

Both return the full generated task list under `plan`, alongside `docx_path` — the response is
never just a black-box file.

## A real bug I hit

Early on, a generated meeting brief had its Introduction section rendered *last*, after the
conclusion. `doc_builder.py` was working exactly as designed — it renders sections in whatever
order the plan provides. The actual bug was in the planner's prompt: it asked for 2–5 tasks but
never said that task order determines document order, so the model was ordering by its own
reasoning flow, not reading order. The fix was one added sentence to the prompt — no code changed.
It's a good reminder that in a system like this, the complexity mostly lives in what you tell the
model, not in the Python around it.

## A deliberate tradeoff: Simplicity vs. Extensibility

This is built in raw Python plus the Groq SDK directly — no LangChain, LangGraph, or CrewAI, even
though all were allowed. With six files and under 250 lines total, every prompt and every
control-flow branch is visible in one place; the ordering bug above was found and fixed in minutes
because there was no framework layer between this code and the actual API call. The honest cost:
if this needed to scale to many agent types, dynamic tool routing, or shared multi-agent memory, a
framework would start paying for itself. For one linear plan → execute → build pipeline, that
abstraction would have been pure overhead.

## License

MIT
