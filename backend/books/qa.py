"""RAG question-answering.

The ``ask()`` function is the full "retrieve → augment-prompt → generate" pipeline.
It is cached on (question, book_id, k) so repeat questions return instantly.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

from .llm_client import chat
from .rag import retrieve

SYSTEM_PROMPT = (
    "You are a helpful book-knowledge assistant. Answer the user's question using ONLY "
    "the numbered sources provided below. If the answer is not in the sources, reply "
    "exactly: \"I don't know based on the available sources.\" Do not invent facts. "
    "Cite sources inline using [1], [2], etc. Keep the answer to 3-5 sentences."
)


def _format_sources_block(sources: list[dict]) -> str:
    lines = ["Sources:"]
    for i, s in enumerate(sources, start=1):
        title = s.get("title") or "Unknown"
        lines.append(f'[{i}] (from "{title}") {s["snippet"]}')
    return "\n".join(lines)


def _build_messages(question: str, sources: list[dict]) -> list[dict]:
    user_content = f"{_format_sources_block(sources)}\n\nQuestion: {question}"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


@lru_cache(maxsize=128)
def _ask_cached(question: str, book_id: Optional[int], k: int) -> tuple:
    """Cached inner implementation. Returns a tuple of (answer, sources_tuple).

    Tuple is used instead of dict so the return value is hashable and
    lru_cache's identity semantics are safe.
    """
    sources = retrieve(question, k=k, book_id=book_id)
    if not sources:
        return (
            "I don't know based on the available sources.",
            tuple(),
        )
    messages = _build_messages(question, sources)
    answer = chat(messages, temperature=0.2, max_tokens=400).strip()
    # Freeze sources into tuple of frozen dicts via tuple-of-tuples? Simpler: keep as tuple of dicts.
    numbered = tuple({"index": i + 1, **s} for i, s in enumerate(sources))
    return (answer, numbered)


def ask(question: str, book_id: Optional[int] = None, k: int = 4) -> dict:
    """Answer a question using RAG. Optionally scope to one book_id."""
    q = (question or "").strip()
    if not q:
        return {"answer": "", "sources": []}
    answer, sources = _ask_cached(q, book_id, k)
    return {"answer": answer, "sources": list(sources)}
