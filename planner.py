import json

from pydantic import ValidationError

from llm_client import call_llm
from models import Plan

PLANNER_PROMPT = """You are an autonomous planning agent. A user has made this request:

"{request}"

Break this request down into 2 to 5 concrete tasks needed to produce a polished business document
that satisfies it. If the request is ambiguous, missing details, or has conflicting requirements,
make reasonable assumptions and proceed rather than asking for clarification.

List the tasks in the order their sections should appear in the final document — typically starting
with an introduction or executive summary and ending with next steps or a conclusion, if applicable.

Return a JSON object with this exact shape:
{{"tasks": [{{"name": "...", "description": "...", "target_section": "..."}}]}}

- "name": short task label
- "description": what this task should produce, including any assumptions you made
- "target_section": the heading this task's output will appear under in the final document
"""

STRICT_SUFFIX = "\n\nReturn ONLY valid JSON. No prose, no markdown fences, no explanation."


def generate_plan(user_request: str) -> Plan:
    prompt = PLANNER_PROMPT.format(request=user_request)
    try:
        raw = call_llm(prompt, json_mode=True)
        return Plan.model_validate(json.loads(raw))
    except (json.JSONDecodeError, ValidationError):
        raw = call_llm(prompt + STRICT_SUFFIX, json_mode=True)
        return Plan.model_validate(json.loads(raw))
