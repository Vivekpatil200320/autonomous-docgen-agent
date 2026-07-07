from fastapi import FastAPI

from doc_builder import build_document
from executor import execute_plan
from models import AgentRequest, AgentResponse
from planner import generate_plan

app = FastAPI(title="Fluid AI Document Agent")


@app.post("/agent", response_model=AgentResponse)
def run_agent(req: AgentRequest) -> AgentResponse:
    plan = generate_plan(req.request)
    sections = execute_plan(plan, req.request)
    title = req.request.strip().splitlines()[0][:60] or "Generated Document"
    docx_path = build_document(sections, title=title)

    section_titles = ", ".join(s.title for s in sections)
    summary = f"Generated a {len(sections)}-section document covering: {section_titles}."

    return AgentResponse(
        original_request=req.request,
        plan=plan,
        summary=summary,
        docx_path=docx_path,
    )
