from llm_client import call_llm
from models import Plan, Section, Task

TASK_PROMPT = """You are writing one section of a business document.

Original user request: "{original_request}"

Section to write: {name}
Section goal: {description}

If concrete figures (timelines, budgets, benchmarks, market data) would strengthen this section,
call get_reference_data to look them up rather than inventing numbers from nothing.

Write clear, well-organized content for this section. Return plain text only, no markdown headers.
"""

SIMPLIFIED_PROMPT = """Write a short section titled "{name}" covering: {description}
Plain text only."""

# Mock tool: the assignment explicitly allows mock data. Gives the executor's LLM call a real,
# autonomously-decided tool invocation instead of only ever producing free-text content.
MOCK_REFERENCE_DATA = {
    "budget": "Typical project budget range: $15k-$60k depending on scope.",
    "timeline": "Typical implementation timeline: 6-10 weeks across comparable projects.",
    "risk": "Most common risks in comparable projects: data migration errors, user adoption lag, scope creep.",
    "market": "Industry growth is estimated at 8-12% year-over-year based on recent sector reports.",
}

REFERENCE_DATA_TOOL = {
    "type": "function",
    "function": {
        "name": "get_reference_data",
        "description": "Look up mock reference benchmarks (budget, timeline, risk, or market data) to ground a section in concrete figures.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "enum": list(MOCK_REFERENCE_DATA),
                    "description": "Which category of benchmark data to retrieve.",
                }
            },
            "required": ["topic"],
        },
    },
}


def get_reference_data(topic: str) -> str:
    return MOCK_REFERENCE_DATA.get(topic, f"No reference data available for '{topic}'.")


def execute_plan(plan: Plan, original_request: str) -> list[Section]:
    sections = []
    for task in plan.tasks:
        sections.append(_execute_task(task, original_request))
    return sections


def _execute_task(task: Task, original_request: str) -> Section:
    try:
        content = call_llm(
            TASK_PROMPT.format(
                original_request=original_request,
                name=task.name,
                description=task.description,
            ),
            tools=[REFERENCE_DATA_TOOL],
            tool_impls={"get_reference_data": get_reference_data},
        )
        return Section(title=task.target_section, content=content)
    except Exception:
        pass

    try:
        content = call_llm(SIMPLIFIED_PROMPT.format(name=task.name, description=task.description))
        return Section(title=task.target_section, content=content)
    except Exception:
        placeholder = (
            f"[Section generation failed after 2 attempts. "
            f"Placeholder — manual follow-up needed for: {task.description}]"
        )
        return Section(title=task.target_section, content=placeholder)
