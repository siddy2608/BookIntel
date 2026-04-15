# Backend (Django API)

This backend powers data ingestion, AI enrichment, retrieval, and serving for BookIntel.
It is a Django 5 + Django REST Framework service mounted at `/api/`.

## Stack

- Django 5
- Django REST Framework
- MySQL (`mysqlclient`)
- BeautifulSoup + requests (scraping)
- SentenceTransformers (`all-MiniLM-L6-v2`) for embeddings
- ChromaDB for vector storage
- OpenAI SDK pointed to LM Studio for chat completions

## Setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env`:

```env
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=True
DB_NAME=book_intel
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306

LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_API_KEY=lm-studio
LM_STUDIO_MODEL=meta-llama-3.1-8b-instruct
```

Apply migrations and run:

```powershell
python manage.py migrate
python manage.py runserver
```

Base URL: `http://localhost:8000/api`

## Environment Variables

| Variable | Purpose | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django secret key | `django-insecure-dev-fallback-change-me` |
| `DJANGO_DEBUG` | Debug mode flag | `True` |
| `DB_NAME` | MySQL database name | `book_intel` |
| `DB_USER` | MySQL username | `root` |
| `DB_PASSWORD` | MySQL password | empty |
| `DB_HOST` | MySQL host | `127.0.0.1` |
| `DB_PORT` | MySQL port | `3306` |
| `LM_STUDIO_BASE_URL` | OpenAI-compatible LM Studio endpoint | `http://localhost:1234/v1` |
| `LM_STUDIO_API_KEY` | Token for LM Studio compatibility | `lm-studio` |
| `LM_STUDIO_MODEL` | Chat model name sent in requests | `meta-llama-3.1-8b-instruct` |

## Data Model

Single core model: `Book`.

- content fields: `title`, `author`, `description`, `body_text`, `source_url`
- commerce/source metadata: `price`, `rating`, `stock`, `cover_url`
- AI-enriched fields: `summary`, `genre`, `sentiment`
- timestamps: `created_at`, `updated_at`

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health/` | health check |
| `GET` | `/books/` | paginated list (`PAGE_SIZE=20`) |
| `GET` | `/books/{id}/` | full book detail |
| `POST` | `/books/upload/?limit=10` | scrape from books.toscrape.com |
| `POST` | `/books/upload/file/` | upload `.txt` / `.md` and index |
| `POST` | `/books/{id}/insights/refresh/` | regenerate summary + genre + sentiment |
| `POST` | `/books/{id}/reindex/` | rebuild vector chunks for one book |
| `GET` | `/books/recommend/{id}/?k=4` | embedding-based recommendations |
| `POST` | `/books/ask/` | RAG answer with cited sources |

## Example Requests

Scrape 25 books:

```bash
curl -X POST "http://localhost:8000/api/books/upload/?limit=25"
```

Ask a scoped question:

```bash
curl -X POST "http://localhost:8000/api/books/ask/" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"What is the central conflict?\", \"book_id\": 3, \"k\": 4}"
```

Upload a local file:

```bash
curl -X POST "http://localhost:8000/api/books/upload/file/" \
  -F "file=@./my_book.txt" \
  -F "title=My Uploaded Book"
```

## Management Commands

Scrape catalog into DB:

```powershell
python manage.py scrape_books --limit 100
```

Reindex all books into Chroma:

```powershell
python manage.py reindex_books
```

## Pipeline Notes

### Scraper pipeline

- crawls `http://books.toscrape.com/catalogue/page-1.html`
- follows pagination and book detail links
- upserts by `source_url` (idempotent)
- extracts title, price, rating, stock, description, and cover URL

### Indexing pipeline

- builds searchable text from title + description + body text
- chunks text (~500 chars, 80-char overlap)
- computes normalized embeddings with MiniLM
- stores vectors + metadata in Chroma collection `book_chunks`

### Q&A pipeline

- retrieves top-k relevant chunks from Chroma
- builds prompt with numbered source snippets
- asks LM Studio chat model
- expects inline citations like `[1]`, `[2]`

### Insights pipeline

- summary: 2-3 sentence brief
- genre: forced label from a fixed list
- sentiment: `positive`, `neutral`, `negative`
- fields persisted on the `Book` row

## Troubleshooting

`django.db.utils.OperationalError` on startup:

- verify MySQL is running
- create DB named `book_intel` (or update `DB_NAME`)
- confirm `DB_USER` / `DB_PASSWORD` are correct

LLM endpoints fail (500 / connection errors):

- start LM Studio
- load an instruct model
- confirm `LM_STUDIO_BASE_URL` and `LM_STUDIO_MODEL`

First embedding call is slow:

- expected behavior; model downloads on first run
- later requests are faster due process-level caching

Q&A returns "I don't know based on the available sources.":

- index may be empty; run `reindex_books`
- uploaded/scraped books may have too little text
- increase `k` in `/books/ask/` request
