"""Document parsing (PDF, DOCX, PPTX, CSV, TXT) and flexible syllabus extraction."""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.utils.sanitize import clean_text, extract_keywords

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt", ".csv"}

MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".txt": "text/plain",
    ".csv": "text/csv",
}


def verify_file_signature(content: bytes, ext: str) -> Tuple[bool, str]:
    """Verify uploaded file extension and basic magic-byte integrity."""
    ext = ext.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported file format '{ext}'. Allowed: PDF, DOCX, PPTX, TXT, CSV."
    if not content:
        return False, "Uploaded file is empty."
    if ext == ".pdf":
        if not content.lstrip()[:5].startswith(b"%PDF-"):
            return False, "File extension is .pdf but content does not have a valid PDF header."
    elif ext in {".docx", ".pptx"}:
        if not content[:4].startswith(b"PK\x03\x04"):
            return False, f"File extension is {ext} but content is not a valid Office Open XML archive."
    else:
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            try:
                content.decode("latin-1")
            except UnicodeDecodeError:
                return False, f"Could not decode {ext} file as text."
    return True, ""


def parse_document(path: Path, ext: str) -> Dict[str, Any]:
    """Parse supported academic documents into page-indexed text and metadata."""
    ext = ext.lower()
    pages: List[Dict[str, Any]] = []
    metadata: Dict[str, Any] = {"parser": ""}

    if ext == ".pdf":
        # Prefer PyMuPDF if optionally installed, otherwise pypdf.
        try:
            import fitz  # type: ignore

            doc = fitz.open(str(path))
            metadata["parser"] = "pymupdf"
            for i, page in enumerate(doc, start=1):
                pages.append({"page_number": i, "text": clean_text(page.get_text("text") or "")})
            doc.close()
        except ImportError:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            metadata["parser"] = "pypdf"
            for i, page in enumerate(reader.pages, start=1):
                txt = page.extract_text() or ""
                pages.append({"page_number": i, "text": clean_text(txt)})
        page_count: Optional[int] = len(pages)

    elif ext == ".docx":
        from docx import Document as DocxDocument

        doc = DocxDocument(str(path))
        metadata["parser"] = "python-docx"
        blocks: List[str] = []
        for para in doc.paragraphs:
            t = clean_text(para.text)
            if not t:
                continue
            style_name = (para.style.name or "").lower() if para.style else ""
            if "heading" in style_name:
                blocks.append(f"## {t}")
            else:
                blocks.append(t)
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(clean_text(cell.text) for cell in row.cells if clean_text(cell.text))
                if row_txt:
                    blocks.append(row_txt)
        # Approximate pages (~2800 chars) only as None since DOCX lacks fixed pagination
        pages.append({"page_number": None, "text": "\n\n".join(blocks)})
        page_count = None

    elif ext == ".pptx":
        from pptx import Presentation

        prs = Presentation(str(path))
        metadata["parser"] = "python-pptx"
        for i, slide in enumerate(prs.slides, start=1):
            texts: List[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    t = clean_text(shape.text_frame.text)
                    if t:
                        texts.append(t)
                if shape.has_table:
                    for row in shape.table.rows:
                        r = " | ".join(clean_text(c.text) for c in row.cells if clean_text(c.text))
                        if r:
                            texts.append(r)
            if texts:
                pages.append({"page_number": i, "text": "\n\n".join(texts)})
        page_count = len(prs.slides)

    elif ext == ".csv":
        raw = path.read_text(encoding="utf-8", errors="replace")
        metadata["parser"] = "csv"
        reader = csv.reader(io.StringIO(raw))
        rows = list(reader)
        if rows:
            headers = rows[0]
            lines = ["Headers: " + ", ".join(clean_text(h) for h in headers)]
            for r in rows[1:250]:
                pairs = [f"{headers[i]}: {val}" for i, val in enumerate(r) if i < len(headers) and val.strip()]
                if pairs:
                    lines.append(" | ".join(pairs))
            pages.append({"page_number": None, "text": "\n".join(lines)})
            metadata["row_count"] = max(0, len(rows) - 1)
            metadata["columns"] = headers[:30]
        page_count = None

    else:  # .txt
        raw = path.read_text(encoding="utf-8", errors="replace")
        metadata["parser"] = "plain_text"
        pages.append({"page_number": None, "text": clean_text(raw)})
        page_count = None

    full_text = "\n\n".join(p["text"] for p in pages if p["text"]).strip()
    metadata["char_count"] = len(full_text)
    metadata["word_count"] = len(full_text.split())
    metadata["keywords"] = extract_keywords(full_text, limit=12)

    return {
        "pages": pages,
        "page_count": page_count,
        "extracted_text": full_text,
        "metadata": metadata,
    }


MODULE_HEADER_RE = re.compile(
    r"^(?:#{1,3}\s*)?(?:unit|module|chapter|week|section|part)\s*([0-9IVX]+)\s*[:.\-–—]\s*(.+)$",
    re.I,
)
BULLET_RE = re.compile(r"^(?:[-*•▪]|\d+[.)])\s+(.+)$")
OBJECTIVE_RE = re.compile(r"^(?:learning\s+objectives?|objectives?|outcomes?)\s*[:\-]\s*(.+)$", re.I)


def parse_syllabus_structure(text: str, filename: str = "syllabus") -> Dict[str, Any]:
    """Extract subject, course title, modules/units, topics, and objectives across varied syllabus formats."""
    lines = [line.strip() for line in clean_text(text).splitlines() if line.strip()]
    subject_name = ""
    course_title = ""
    modules: List[Dict[str, Any]] = []
    current_mod: Optional[Dict[str, Any]] = None

    for line in lines[:500]:
        if not course_title and len(line) <= 100 and re.search(r"course|syllabus|curriculum", line, re.I):
            cleaned_line = re.sub(r"^(?:course\s*title|syllabus|subject)\s*[:\-]\s*", "", line, flags=re.I).strip()
            if cleaned_line and len(cleaned_line) >= 3:
                course_title = cleaned_line
                continue
        if not subject_name and re.match(r"^subject\s*[:\-]\s*(.+)$", line, re.I):
            subject_name = re.sub(r"^subject\s*[:\-]\s*", "", line, flags=re.I).strip()
            continue

        m = MODULE_HEADER_RE.match(line)
        if m:
            if current_mod:
                modules.append(current_mod)
            current_mod = {
                "title": f"{m.group(2).strip()}",
                "topics": [],
                "learning_objectives": [],
            }
            continue

        if line.startswith("## "):
            if current_mod:
                modules.append(current_mod)
            current_mod = {"title": line[3:].strip(), "topics": [], "learning_objectives": []}
            continue

        obj = OBJECTIVE_RE.match(line)
        if obj and current_mod:
            parts = [p.strip() for p in re.split(r"[;|]", obj.group(1)) if len(p.strip()) >= 4]
            current_mod["learning_objectives"].extend(parts[:6])
            continue

        b = BULLET_RE.match(line)
        if b:
            item = b.group(1).strip()
            # Split inline comma/semicolon lists only when concise
            if len(item) > 120:
                item = item[:117] + "..."
            if current_mod is None:
                current_mod = {"title": "Core Topics", "topics": [], "learning_objectives": []}
            current_mod["topics"].append(item)
            continue

        # Fallback: short colon-separated topic lists on a line inside a module
        if current_mod is not None and "," in line and len(line) <= 220 and not line.endswith("."):
            parts = [p.strip() for p in line.split(",") if 2 <= len(p.strip()) <= 65]
            if len(parts) >= 2:
                current_mod["topics"].extend(parts)

    if current_mod:
        modules.append(current_mod)

    # Deduplicate & ensure non-empty fallback structure
    clean_modules = []
    for mod in modules:
        topics = []
        seen = set()
        for t in mod["topics"]:
            k = t.lower()
            if k not in seen and len(t) >= 2:
                seen.add(k)
                topics.append(t)
        if topics or mod["title"]:
            clean_modules.append(
                {
                    "title": mod["title"][:160],
                    "topics": topics[:20],
                    "learning_objectives": mod["learning_objectives"][:8],
                }
            )

    if not clean_modules:
        kws = extract_keywords(text, limit=8)
        clean_modules = [
            {
                "title": "Extracted Key Topics",
                "topics": [k.title() for k in kws] if kws else ["Core Concepts"],
                "learning_objectives": ["Review and edit extracted syllabus topics before saving."],
            }
        ]

    base_title = Path(filename).stem.replace("_", " ").replace("-", " ").title()
    return {
        "subject_name": subject_name or base_title[:60] or "General Studies",
        "course_title": course_title or base_title[:120] or "Imported Course",
        "modules": clean_modules,
        "format_note": "Parsed heuristically; please review and edit module titles and topics before confirming.",
    }
