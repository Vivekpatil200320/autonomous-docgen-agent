# Security Policy

Autonomous DocGen Agent is a single-endpoint demo service (`POST /agent`) that turns a natural-language
request into a generated `.docx` file via LLM calls. It has no authentication and is intended for local
or personal-portfolio use, not production/multi-tenant deployment.

## Threat model

The primary risks are (1) the request text flowing directly into LLM prompts with no sanitization, and
(2) generated files being written to local disk.

## Current state

- **No authentication.** The `/agent` route accepts any request from anyone who can reach it. Do not
  deploy this publicly without adding an auth layer.
- **Prompt injection is not mitigated.** The user's `request` field is passed to the planner and executor
  LLM calls largely as-is. This is a known, accepted limitation of the current design, not a hardened
  boundary — do not feed it untrusted input in a context where a manipulated plan or generated document
  content would matter.
- **`GROQ_API_KEY`** is read from the environment (`.env`, gitignored) and never returned to the client.
- **Generated `.docx` files** are written to local disk by `doc_builder.py`; there's no path traversal
  surface today since filenames are derived internally, not from client-supplied paths.
- **The reference-data tool call (`get_reference_data`)** returns static mock data — it does not make
  any outbound network or database call, so there's no SSRF surface there.

## Reporting

This is a personal/portfolio project. If you find an issue, open a GitHub issue on this repo.
