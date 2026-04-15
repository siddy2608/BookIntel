"""RAG pipeline: chunk book text, embed chunks, store them in ChromaDB, retrieve on query.

This module is the "R" of RAG. Step 7 uses ``retrieve()`` to build an LLM prompt
augmented with the retrieved chunks as context.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache

import chromadb
from chromadb.config import Settings
from django.conf import settings as dj_settings

from .insights import _embedder  # reuse the same SentenceTransformer singleton
from .models import Book

log = logging.getLogger(__name__)

CHROMA_PATH = dj_settings.BASE_DIR / "chroma_store"
COLLECTION_NAME = "book_chunks"


@lru_cache(maxsize=1)
def _chroma_client() -> chromadb.ClientAPI:
    CHROMA_PATH.mkdir(exist_ok=True)
    return chromadb.PersistentClient(
        path=str(CHROMA_PATH),
        settings=Settings(anonymized_telemetry=False),
    )


@lru_cache(maxsize=1)
def _collection():
    # HNSW cosine metric — matches how MiniLM embeddings want to be compared.
    return _chroma_client().get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


# --- Chunking ---------------------------------------------------------------

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def chunk_text(text: str, size: int = 500, overlap: int = 80) -> list[str]:
    """Split text into ~size-char chunks, respecting sentence boundaries + overlap.

    Strategy:
      1. Split on sentence boundaries (.!? followed by whitespace).
      2. Greedily pack sentences into chunks up to `size`.
      3. After packing, prepend the last `overlap` chars of chunk N-1 to chunk N,
         so meaning near a boundary isn't lost.
    """
    text = (text or "").strip()
    if not text:
        return []

    sentences = [s for s in _SENTENCE_SPLIT.split(text) if s]
    chunks: list[str] = []
    current = ""
    for s in sentences:
        if len(current) + len(s) + 1 <= size:
            current = f"{current} {s}".strip() if current else s
            continue
        if current:
            chunks.append(current)
        # A single sentence longer than `size` — slice it with overlap.
        if len(s) > size:
            stride = max(1, size - overlap)
            for i in range(0, len(s), stride):
                chunks.append(s[i : i + size])
            current = ""
        else:
            current = s
    if current:
        chunks.append(current)

    if overlap <= 0 or len(chunks) <= 1:
        return chunks

    overlapped = [chunks[0]]
    for i in range(1, len(chunks)):
        tail = chunks[i - 1][-overlap:]
        overlapped.append(f"{tail} {chunks[i]}".strip())
    return overlapped


# --- Indexing ---------------------------------------------------------------

def _text_for_indexing(book: Book) -> str:
    """Combine the fields worth searching over."""
    parts = [book.title]
    if book.description:
        parts.append(book.description)
    if book.body_text:
        parts.append(book.body_text)
    return "\n\n".join(p for p in parts if p)


def index_book(book: Book) -> int:
    """Chunk + embed + upsert this book's text into Chroma. Returns chunk count."""
    text = _text_for_indexing(book)
    chunks = chunk_text(text)
    if not chunks:
        return 0

    ids = [f"book-{book.id}-chunk-{i}" for i in range(len(chunks))]
    embeddings = _embedder().encode(chunks, normalize_embeddings=True).tolist()
    metadatas = [
        {"book_id": book.id, "chunk_index": i, "title": book.title}
        for i in range(len(chunks))
    ]

    coll = _collection()
    # Idempotency: delete any prior chunks for this book before adding fresh ones.
    existing = coll.get(where={"book_id": book.id})
    if existing["ids"]:
        coll.delete(ids=existing["ids"])
    coll.add(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)
    log.info("Indexed book id=%s with %d chunks", book.id, len(chunks))
    return len(chunks)


def index_all_books() -> dict:
    total_chunks = 0
    books_indexed = 0
    for book in Book.objects.all():
        n = index_book(book)
        total_chunks += n
        if n > 0:
            books_indexed += 1
    return {"books_indexed": books_indexed, "chunks": total_chunks}


# --- Retrieval --------------------------------------------------------------

def retrieve(query: str, k: int = 4, book_id: int | None = None) -> list[dict]:
    """Vector-search top-k chunks by semantic similarity to `query`.

    If `book_id` is given, results are filtered to that book only.
    """
    if not (query or "").strip():
        return []

    q_vec = _embedder().encode([query], normalize_embeddings=True).tolist()[0]
    coll = _collection()
    where = {"book_id": book_id} if book_id is not None else None

    res = coll.query(query_embeddings=[q_vec], n_results=k, where=where)

    # Chroma returns list-of-lists shape (one per query); we sent one.
    ids = res["ids"][0]
    docs = res["documents"][0]
    metas = res["metadatas"][0]
    dists = (res.get("distances") or [[None] * len(ids)])[0]

    out = []
    for cid, doc, meta, dist in zip(ids, docs, metas, dists):
        out.append(
            {
                "chunk_id": cid,
                "book_id": meta.get("book_id"),
                "title": meta.get("title"),
                "chunk_index": meta.get("chunk_index"),
                "snippet": doc,
                # cosine distance; similarity = 1 - distance
                "similarity": round(1 - float(dist), 4) if dist is not None else None,
            }
        )
    return out
