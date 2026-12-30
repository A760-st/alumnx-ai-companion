import hashlib
import math
import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.db_models import KnowledgeChunk, KnowledgeDocument
from app.services.gemini_service import GeminiService


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _keyword_score(query: str, text: str) -> float:
    q_terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    if not q_terms:
        return 0.0
    t_lower = text.lower()
    hits = sum(1 for term in q_terms if term in t_lower)
    return hits / len(q_terms)


def chunk_markdown_document(content: str, max_chars: int = 1000, overlap: int = 150) -> List[Tuple[str, str]]:
    """
    Splits a document into (section_title, chunk_text) pairs, preserving markdown headings.
    """
    lines = content.splitlines()
    sections: List[Tuple[str, List[str]]] = []
    current_section = "Overview"
    current_lines: List[str] = []

    for line in lines:
        if line.strip().startswith("#"):
            if current_lines:
                sections.append((current_section, current_lines))
            current_section = line.lstrip("#").strip() or "Overview"
            current_lines = [line]
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_section, current_lines))

    chunks: List[Tuple[str, str]] = []
    for sec_title, sec_lines in sections:
        sec_text = "\n".join(sec_lines).strip()
        if not sec_text:
            continue
        if len(sec_text) <= max_chars:
            chunks.append((sec_title, sec_text))
        else:
            start = 0
            while start < len(sec_text):
                end = min(len(sec_text), start + max_chars)
                chunks.append((sec_title, sec_text[start:end].strip()))
                if end == len(sec_text):
                    break
                start = max(0, end - overlap)
    return chunks


def ingest_document(
    db: Session,
    *,
    title: str,
    source_name: str,
    content: str,
    doc_metadata: Optional[Dict[str, Any]] = None,
    force_reindex: bool = False,
) -> Dict[str, Any]:
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    existing = db.query(KnowledgeDocument).filter(KnowledgeDocument.content_hash == content_hash).first()
    if existing and not force_reindex:
        return {"status": "skipped_duplicate", "document_id": existing.id, "chunks": 0}

    if existing and force_reindex:
        db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == existing.id).delete()
        db.delete(existing)
        db.commit()

    doc = KnowledgeDocument(
        title=title,
        source_name=source_name,
        content_hash=content_hash,
        doc_metadata=doc_metadata or {},
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    gemini = GeminiService()
    raw_chunks = chunk_markdown_document(content)
    for idx, (section_title, chunk_text) in enumerate(raw_chunks):
        embedding = gemini.embed_text(chunk_text) if gemini.is_configured else None
        chunk = KnowledgeChunk(
            document_id=doc.id,
            chunk_index=idx,
            section_title=section_title,
            content=chunk_text,
            embedding=embedding,
            chunk_metadata={"source_name": source_name, "title": title},
        )
        db.add(chunk)
    db.commit()
    return {"status": "ingested", "document_id": doc.id, "chunks": len(raw_chunks)}


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    chunks = db.query(KnowledgeChunk).all()
    if not chunks:
        return []

    gemini = GeminiService()
    query_embedding = gemini.embed_text(query) if gemini.is_configured else None

    scored: List[Tuple[float, KnowledgeChunk]] = []
    for chunk in chunks:
        if query_embedding and chunk.embedding:
            score = _cosine_similarity(query_embedding, chunk.embedding)
        else:
            score = _keyword_score(query, chunk.content)
        if score > 0.05:
            scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    results: List[Dict[str, Any]] = []
    for score, chunk in scored[:top_k]:
        meta = chunk.chunk_metadata or {}
        results.append(
            {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "title": meta.get("title", "Alumnx Knowledge Base"),
                "source_name": meta.get("source_name", "knowledge_base"),
                "section": chunk.section_title,
                "content": chunk.content,
                "score": round(float(score), 4),
            }
        )
    return results
