import re
import time
from pathlib import Path

from docx import Document

from models import Section

OUTPUT_DIR = Path("output")


def build_document(sections: list[Section], title: str) -> str:
    OUTPUT_DIR.mkdir(exist_ok=True)

    doc = Document()
    doc.add_heading(title, level=0)
    for section in sections:
        doc.add_heading(section.title, level=1)
        doc.add_paragraph(section.content)

    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50] or "document"
    filename = f"{slug}-{int(time.time())}.docx"
    path = OUTPUT_DIR / filename
    doc.save(str(path))
    return str(path)
