from pydantic import BaseModel


class AgentRequest(BaseModel):
    request: str


class Task(BaseModel):
    name: str
    description: str
    target_section: str


class Plan(BaseModel):
    tasks: list[Task]


class Section(BaseModel):
    title: str
    content: str


class AgentResponse(BaseModel):
    original_request: str
    plan: Plan
    summary: str
    docx_path: str
