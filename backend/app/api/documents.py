"""Uploaded document ingestion, RAG indexing, and syllabus import routes."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.curriculum import Course, Enrollment, Subject, Topic
from app.models.tutor import DocumentChunk, UploadedDocument
from app.models.user import User
from app.schemas.learning import DocumentOut, SyllabusConfirmRequest
from app.services.document_parser.parser import (
    MIME_BY_EXT,
    parse_document,
    parse_syllabus_structure,
    verify_file_signature,
)
from app.services.rag.retriever import index_document_chunks
from app.utils.sanitize import slugify

router = APIRouter(prefix="/api", tags=["documents"])


def _doc_to_out(db: Session, doc: UploadedDocument) -> DocumentOut:
    cnt = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).count()
    return DocumentOut(
        id=doc.id,
        filename=doc.filename,
        mime_type=doc.mime_type,
        file_size_bytes=doc.file_size_bytes,
        file_ext=doc.file_ext,
        page_count=doc.page_count,
        doc_kind=doc.doc_kind,
        status=doc.status,
        error_message=doc.error_message,
        doc_metadata=doc.doc_metadata or {},
        chunk_count=cnt,
        uploaded_at=doc.uploaded_at,
    )


async def _ingest_upload(
    file: UploadFile,
    db: Session,
    user: User,
    doc_kind: str = "study_material",
    subject_id: Optional[int] = None,
    course_id: Optional[int] = None,
) -> UploadedDocument:
    original_name = Path(file.filename or "document.txt").name[:250]
    ext = Path(original_name).suffix.lower()
    raw = await file.read()

    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB.",
        )

    ok, err = verify_file_signature(raw, ext)
    if not ok:
        raise HTTPException(status_code=400, detail=err)

    user_dir = settings.upload_path / f"u_{user.id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = (user_dir / stored_name).resolve()
    # Prevent path traversal
    if not str(dest).startswith(str(user_dir.resolve())):
        raise HTTPException(status_code=400, detail="Invalid file path.")
    dest.write_bytes(raw)

    doc = UploadedDocument(
        user_id=user.id,
        course_id=course_id,
        subject_id=subject_id,
        filename=original_name,
        storage_path=str(dest),
        mime_type=MIME_BY_EXT.get(ext, file.content_type or "application/octet-stream"),
        file_size_bytes=len(raw),
        file_ext=ext,
        doc_kind=doc_kind,
        status="pending",
    )
    db.add(doc)
    db.flush()

    try:
        parsed = parse_document(dest, ext)
        doc.page_count = parsed["page_count"]
        doc.extracted_text = parsed["extracted_text"]
        doc.doc_metadata = parsed["metadata"]
        doc.status = "processed"
        index_document_chunks(db, doc, parsed["pages"])
    except Exception as exc:
        doc.status = "failed"
        doc.error_message = str(exc)[:500]
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/documents/upload", response_model=DocumentOut, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    doc_kind: str = Form(default="study_material"),
    subject_id: Optional[int] = Form(default=None),
    course_id: Optional[int] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    kind = "syllabus" if doc_kind == "syllabus" else "study_material"
    doc = await _ingest_upload(file, db, user, doc_kind=kind, subject_id=subject_id, course_id=course_id)
    return _doc_to_out(db, doc)


@router.get("/documents", response_model=List[DocumentOut])
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = (
        db.query(UploadedDocument)
        .filter(UploadedDocument.user_id == user.id)
        .order_by(UploadedDocument.uploaded_at.desc())
        .all()
    )
    return [_doc_to_out(db, d) for d in docs]


@router.post("/documents/{doc_id}/analyze")
def analyze_document(doc_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Dict[str, Any]:
    doc = db.query(UploadedDocument).filter(
        UploadedDocument.id == doc_id, UploadedDocument.user_id == user.id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).order_by(DocumentChunk.chunk_index).all()
    preview_sections = list({c.section_title for c in chunks if c.section_title})[:12]
    summary = (doc.extracted_text or "")[:650]
    return {
        "document_id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "page_count": doc.page_count,
        "chunk_count": len(chunks),
        "word_count": (doc.doc_metadata or {}).get("word_count", 0),
        "keywords": (doc.doc_metadata or {}).get("keywords", []),
        "detected_sections": preview_sections,
        "excerpt_preview": summary,
    }


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(UploadedDocument).filter(
        UploadedDocument.id == doc_id, UploadedDocument.user_id == user.id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    try:
        if doc.storage_path and os.path.exists(doc.storage_path):
            os.remove(doc.storage_path)
    except OSError:
        pass
    db.delete(doc)
    db.commit()
    return {"deleted": True, "document_id": doc_id}


@router.post("/syllabus/import")
async def import_syllabus(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Upload PDF/DOCX/TXT syllabus and return editable parsed modules/topics."""
    doc = await _ingest_upload(file, db, user, doc_kind="syllabus")
    if doc.status != "processed":
        raise HTTPException(status_code=422, detail=f"Could not parse syllabus: {doc.error_message}")
    parsed = parse_syllabus_structure(doc.extracted_text, doc.filename)
    return {
        "document_id": doc.id,
        "filename": doc.filename,
        **parsed,
    }


@router.post("/syllabus/confirm")
def confirm_syllabus(
    payload: SyllabusConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Save reviewed & edited syllabus structure as a personal subject, course, and topics."""
    subj = db.query(Subject).filter(Subject.name.ilike(payload.subject_name.strip())).first()
    if not subj:
        subj = Subject(
            name=payload.subject_name.strip(),
            slug=slugify(payload.subject_name) + f"-{user.id}",
            description="Created from imported syllabus.",
            category="Custom",
            icon="BookMarked",
            is_custom=True,
            created_by_user_id=user.id,
        )
        db.add(subj)
        db.flush()

    course = Course(
        subject_id=subj.id,
        title=payload.course_title.strip(),
        description="Imported from student syllabus and reviewed.",
        difficulty=payload.difficulty,
        estimated_hours=max(2.0, float(sum(max(1, len(m.get("topics", []))) for m in payload.modules)) * 1.5),
        is_published=False,
        created_by_user_id=user.id,
    )
    db.add(course)
    db.flush()
    db.add(Enrollment(user_id=user.id, course_id=course.id, status="active"))

    created_topics = 0
    order = 0
    prev_title = None
    for mod in payload.modules:
        mod_title = str(mod.get("title") or "Module").strip()
        objectives = [str(o).strip() for o in (mod.get("learning_objectives") or []) if str(o).strip()]
        t_list = [str(t).strip() for t in (mod.get("topics") or []) if str(t).strip()]
        if not t_list:
            t_list = [mod_title]
        for t_title in t_list:
            db.add(
                Topic(
                    course_id=course.id,
                    title=t_title[:180],
                    description=f"Module: {mod_title}",
                    order_index=order,
                    difficulty=payload.difficulty,
                    estimated_minutes=45,
                    prerequisite_data=[prev_title] if prev_title else [],
                    learning_objectives=objectives or [f"Understand {t_title}."],
                    keywords=[w.lower() for w in t_title.split() if len(w) >= 3][:6],
                    summary_notes=f"Imported syllabus topic from module '{mod_title}'.",
                )
            )
            prev_title = t_title[:180]
            order += 1
            created_topics += 1

    db.commit()
    return {
        "subject_id": subj.id,
        "course_id": course.id,
        "course_title": course.title,
        "topics_created": created_topics,
    }
