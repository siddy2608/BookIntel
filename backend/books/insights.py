"""Per-book AI insights.

Three LLM-powered functions (summary, genre, sentiment) and one local
embedding-based function (recommend_similar). The rule of thumb:
- Creative / judgment tasks     → LLM
- Similarity / ranking tasks    → embeddings + vector math
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from .llm_client import chat
from .models import Book

# --- Config ---
GENRES = [
    "Fiction",
    "Nonfiction",
    "Fantasy",
    "Science Fiction",
    "Mystery",
    "Romance",
    "Biography",
    "Self-Help",
]

SENTIMENTS = ("positive", "neutral", "negative")

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


# --- LLM-powered: genre / sentiment / summary -------------------------------

def classify_genre(description: str) -> str:
    if not description.strip():
        return ""
    sys_prompt = (
        "You are a strict book genre classifier. Reply with EXACTLY ONE of these "
        "labels and nothing else: " + ", ".join(GENRES) + "."
    )
    raw = chat(
        [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": description[:1500]},
        ],
        temperature=0.0,
        max_tokens=10,
    ).strip().strip(".").strip()
    # Defensive fuzzy match: the model sometimes adds punctuation or extra words.
    # Check longer genres first so "Nonfiction" wins before "Fiction" matches inside it.
    for g in sorted(GENRES, key=len, reverse=True):
        if g.lower() in raw.lower():
            return g
    return "Fiction"  # safe fallback


def analyze_sentiment(description: str) -> str:
    if not description.strip():
        return ""
    sys_prompt = (
        "You are a sentiment classifier. Reply with EXACTLY one word: "
        "positive, neutral, or negative."
    )
    raw = chat(
        [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": description[:1500]},
        ],
        temperature=0.0,
        max_tokens=5,
    ).strip().lower()
    for s in SENTIMENTS:
        if s in raw:
            return s
    return "neutral"


def summarize(description: str) -> str:
    if not description.strip():
        return ""
    sys_prompt = (
        "You are a concise book summarizer. Given a book description, return a "
        "2-3 sentence summary in plain English. No headings, no bullets, no quotes."
    )
    return chat(
        [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": description[:3000]},
        ],
        temperature=0.3,
        max_tokens=200,
    ).strip()


def refresh_insights(book: Book) -> Book:
    """Run all three LLM insight functions on one book and persist the results."""
    text = book.description or book.body_text or ""
    if not text.strip():
        return book
    book.summary = summarize(text)
    book.genre = classify_genre(text)
    book.sentiment = analyze_sentiment(text)
    book.save(update_fields=["summary", "genre", "sentiment", "updated_at"])
    return book


# --- Embeddings-powered: similarity recommendations -------------------------

@lru_cache(maxsize=1)
def _embedder() -> SentenceTransformer:
    """Load the embedding model once per process (first call is slow)."""
    return SentenceTransformer(EMBEDDING_MODEL)


def _text_for_book(b: Book) -> str:
    return " ".join(filter(None, [b.title, b.genre, b.description])) or b.title


def recommend_similar(book_id: int, k: int = 4) -> list[dict]:
    """Return the top-k most similar books to the given book, by description embedding."""
    try:
        target = Book.objects.get(pk=book_id)
    except Book.DoesNotExist:
        return []

    others = list(Book.objects.exclude(pk=book_id))
    if not others:
        return []

    model = _embedder()
    # normalize_embeddings=True makes cosine similarity == dot product, which is a cheap numpy op.
    target_vec = model.encode([_text_for_book(target)], normalize_embeddings=True)[0]
    other_vecs = model.encode(
        [_text_for_book(b) for b in others], normalize_embeddings=True
    )
    sims = other_vecs @ target_vec  # shape (N,)
    top_idx = np.argsort(-sims)[:k]

    return [
        {
            "id": others[i].id,
            "title": others[i].title,
            "genre": others[i].genre,
            "score": round(float(sims[i]), 4),
        }
        for i in top_idx
    ]
