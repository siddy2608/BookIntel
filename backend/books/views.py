from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from .insights import recommend_similar, refresh_insights
from .models import Book
from .qa import ask as rag_ask
from .rag import index_book
from .scraper import scrape_books
from .serializers import BookDetailSerializer, BookListSerializer


@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "service": "book-intel-api"})


class BookViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/books/      → list (paginated)
    GET /api/books/{id}/ → detail
    """

    queryset = Book.objects.all()

    def get_serializer_class(self):
        if self.action == "list":
            return BookListSerializer
        return BookDetailSerializer


@api_view(["GET"])
def recommend_books(request, book_id):
    """Return top-k books similar to the given book_id, using description embeddings."""
    raw = request.query_params.get("k", "4")
    try:
        k = int(raw)
    except (TypeError, ValueError):
        k = 4
    k = max(1, min(k, 20))
    recs = recommend_similar(book_id=book_id, k=k)
    return Response({"book_id": book_id, "recommendations": recs})


@api_view(["POST"])
def refresh_book_insights(request, book_id):
    """Run summary + genre + sentiment LLM calls on one book and persist them."""
    book = get_object_or_404(Book, pk=book_id)
    refresh_insights(book)
    return Response(BookDetailSerializer(book).data)


@api_view(["POST"])
def reindex_book(request, book_id):
    """Chunk + embed + upsert this book's text into ChromaDB."""
    book = get_object_or_404(Book, pk=book_id)
    chunks = index_book(book)
    return Response({"book_id": book.id, "title": book.title, "chunks": chunks})


MAX_UPLOAD_BYTES = 1_000_000  # 1 MB cap for the learning demo


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def upload_book_file(request):
    """Create a Book from a user-uploaded text file (.txt / .md), then index it.

    Form fields:
        file   (File, required) — the text content
        title  (str, optional)  — defaults to the filename without extension
        author (str, optional)
    """
    f = request.FILES.get("file")
    if not f:
        return Response(
            {"detail": "`file` is required (multipart/form-data)."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if f.size == 0:
        return Response({"detail": "File is empty."}, status=status.HTTP_400_BAD_REQUEST)
    if f.size > MAX_UPLOAD_BYTES:
        return Response(
            {"detail": f"File too large (max {MAX_UPLOAD_BYTES} bytes)."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Decode as UTF-8; replace un-decodable bytes rather than crash.
    raw = f.read().decode("utf-8", errors="replace").strip()
    if not raw:
        return Response(
            {"detail": "File has no readable text."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    title = (request.data.get("title") or f.name.rsplit(".", 1)[0]).strip() or f.name
    author = (request.data.get("author") or "").strip()

    book = Book.objects.create(
        title=title[:255],
        author=author[:255],
        body_text=raw,
        description=raw[:500],  # short excerpt so list views look sensible
        source_url=f"upload://{f.name}"[:500],
    )

    chunks = index_book(book)

    return Response(
        {
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "chars": len(raw),
            "chunks": chunks,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
def upload_books(request):
    """Trigger a scrape of books.toscrape.com.

    Query params:
        limit (int, optional, default=10, max=200) — how many books to scrape.
    """
    raw = request.query_params.get("limit", "10")
    try:
        limit = int(raw)
    except (TypeError, ValueError):
        limit = 10
    limit = max(1, min(limit, 200))  # safety cap for synchronous request

    result = scrape_books(limit=limit)
    return Response({"scraped_limit": limit, **result})


@api_view(["POST"])
def ask_books(request):
    """Answer a question about one or all books using RAG + LM Studio.

    Request body:
        question (str, required)
        book_id  (int, optional) — scope to a single book
        k        (int, optional, default=4, max=20)
    """
    data = request.data or {}
    question = (data.get("question") or "").strip()
    if not question:
        return Response(
            {"detail": "`question` is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    book_id = data.get("book_id")
    if book_id is not None:
        try:
            book_id = int(book_id)
        except (TypeError, ValueError):
            book_id = None

    try:
        k = max(1, min(int(data.get("k", 4)), 20))
    except (TypeError, ValueError):
        k = 4

    result = rag_ask(question, book_id=book_id, k=k)
    return Response({"question": question, "book_id": book_id, **result})
