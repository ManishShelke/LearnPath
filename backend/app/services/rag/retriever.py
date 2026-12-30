"""Document chunking and hybrid semantic + lexical RAG retrieval."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from sqlalchemy.orm import Session

from app.models.tutor import DocumentChunk, UploadedDocument
from app.services.rag.embeddings import cosine_similarity, embed_text, embed_texts
from app.utils.sanitize import clean_text, neutralize_untrusted_text

TOKEN_RE = re.compile(r"[A-Za-z0-9_+#]{2,}")
HEADING_RE = re.compile(r"^(#{1,4}\s+.+|(?:chapter|unit|module|section|lecture)\s+\d+[:.\s-]*.*)$", re.I)


@dataclass
class ChunkDraft:
    chunk_index: int
    chunk_text: str
    page_number: Optional[int]
    section_title: Optional[str]


def chunk_pages(
    pages: Sequence[Dict[str, Any]],
    chunk_size: int = 850,
    overlap: int = 140,
) -> List[ChunkDraft]:
    """Split extracted pages into overlapping semantic chunks preserving page & section metadata."""
    drafts: List[ChunkDraft] = []
    idx = 0
    current_section: Optional[str] = None

    for page in pages:
        page_num = page.get("page_number")
        raw_text = clean_text(str(page.get("text", "")))
        if not raw_text:
            continue
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", raw_text) if p.strip()]
        buffer = ""
        for para in paragraphs:
            first_line = para.splitlines()[0].strip()
            if len(first_line) <= 95 and (HEADING_RE.match(first_line) or first_line.endswith(":")):
                current_section = first_line.lstrip("#").strip()[:190]
            if len(buffer) + len(para) + 2 <= chunk_size:
                buffer = f"{buffer}\n\n{para}".strip() if buffer else para
            else:
                if buffer:
                    drafts.append(ChunkDraft(idx, buffer, page_num, current_section))
                    idx += 1
                    tail = buffer[-overlap:] if overlap > 0 and len(buffer) > overlap else ""
                    buffer = f"{tail} {para}".strip() if tail else para
                else:
                    # Single long paragraph: sliding window split
                    pos = 0
                    while pos < len(para):
                        part = para[pos : pos + chunk_size].strip()
                        if part:
                            drafts.append(ChunkDraft(idx, part, page_num, current_section))
                            idx += 1
                        pos += max(1, chunk_size - overlap)
                    buffer = ""
        if buffer:
            drafts.append(ChunkDraft(idx, buffer, page_num, current_section))
            idx += 1
    return drafts


def index_document_chunks(db: Session, document: UploadedDocument, pages: Sequence[Dict[str, Any]]) -> int:
    """Replace chunks for a document and persist embeddings."""
    db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
    drafts = chunk_pages(pages)
    if not drafts:
        return 0
    vectors = embed_texts([d.chunk_text for d in drafts])
    for d, vec in zip(drafts, vectors):
        db.add(
            DocumentChunk(
                document_id=document.id,
                chunk_index=d.chunk_index,
                chunk_text=d.chunk_text,
                page_number=d.page_number,
                section_title=d.section_title,
                embedding=vec,
            )
        )
    db.flush()
    return len(drafts)


def _lexical_overlap(query: str, text: str) -> float:
    q_tokens = {t.lower() for t in TOKEN_RE.findall(query) if len(t) >= 2}
    if not q_tokens:
        return 0.0
    t_tokens = {t.lower() for t in TOKEN_RE.findall(text)}
    hits = len(q_tokens & t_tokens)
    return hits / len(q_tokens)


def retrieve_relevant_chunks(
    db: Session,
    user_id: int,
    query: str,
    document_ids: Optional[List[int]] = None,
    top_k: int = 4,
    min_score: float = 0.14,
) -> List[Dict[str, Any]]:
    """Retrieve the most relevant user-owned document chunks with hybrid dense + lexical scoring."""
    q = db.query(DocumentChunk, UploadedDocument).join(
        UploadedDocument, DocumentChunk.document_id == UploadedDocument.id
    ).filter(UploadedDocument.user_id == user_id, UploadedDocument.status == "processed")

    if document_ids:
        q = q.filter(UploadedDocument.id.in_(document_ids))

    rows = q.limit(600).all()
    if not rows:
        return []

    query_vec = embed_text(query)
    scored: List[tuple[float, DocumentChunk, UploadedDocument]] = []
    for chunk, doc in rows:
        sem = max(0.0, cosine_similarity(query_vec, chunk.embedding))
        lex = _lexical_overlap(query, chunk.chunk_text)
        score = 0.58 * sem + 0.42 * lex
        if score >= min_score:
            scored.append((score, chunk, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    results: List[Dict[str, Any]] = []
    for score, chunk, doc in scored[:top_k]:
        safe_excerpt = neutralize_untrusted_text(chunk.chunk_text)
        results.append(
            {
                "document_id": doc.id,
                "document_name": doc.filename,
                "page_number": chunk.page_number,
                "section_title": chunk.section_title,
                "chunk_index": chunk.chunk_index,
                "relevance_score": round(score, 3),
                "excerpt": safe_excerpt[:550] + ("..." if len(safe_excerpt) > 550 else ""),
                "full_text": safe_excerpt,
            }
        )
    return results
