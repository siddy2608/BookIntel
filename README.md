# BookIntel

BookIntel is a full-stack book exploration app built with Django + Next.js.
It supports three data paths:

- scrape books from `books.toscrape.com`
- upload your own `.txt` / `.md` books
- run AI-powered summary, sentiment, genre tagging, recommendations, and RAG Q&A

The repository contains two apps:

- `backend/` Django REST API, scraping, embeddings, retrieval, AI insight pipelines
- `frontend/` Next.js 14 App Router UI

## What It Does

- Library browsing with paginated book cards
- Book detail pages with metadata, summary, and source description
- "Generate insights" button (summary + genre + sentiment via LM Studio)
- Similar-book recommendations (embedding cosine similarity)
- Ask-a-question per book with source citations
- Upload flow for local `.txt` / `.md` files (auto-indexed for RAG)

## System Layout

```text
Next.js UI (localhost:3000)
        |
        v
Django REST API (localhost:8000/api)
        |
        +--> MySQL (Book records)
        +--> ChromaDB on disk (chunk embeddings)
        +--> SentenceTransformer model (local embeddings)
        +--> LM Studio OpenAI-compatible endpoint (LLM tasks)
```

## Repository Layout

```text
.
|-- backend/
|   |-- books/                    # models, API views, scraper, RAG, insights
|   |-- config/                   # Django settings + URL routing
|   |-- chroma_store/             # local vector DB persistence
|   `-- manage.py
|-- frontend/
|   |-- app/                      # routes (/, /upload, /books/[id])
|   |-- components/               # UI pieces (dropzone, QA box, cards)
|   `-- lib/api.ts                # typed backend client
`-- README.md
```

## Quick Start

### 1) Backend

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

Run migrations and start API:

```powershell
python manage.py migrate
python manage.py runserver
```

### 2) Frontend

```powershell
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_BASE=http://localhost:8000/api
```

Start UI:

```powershell
npm run dev
```

Open `http://localhost:3000`.

### 3) Load Data

Use either option:

- UI: open `/upload` and run scraper or upload a local file
- CLI:

```powershell
cd backend
python manage.py scrape_books --limit 20
python manage.py reindex_books
```

## Feature Dependencies

- Scraping (`/books/upload/`) needs internet access to `books.toscrape.com`.
- Embeddings need the `sentence-transformers/all-MiniLM-L6-v2` model (downloaded on first use).
- Summary/genre/sentiment/Q&A need LM Studio running with a loaded chat model.
- Recommendations and vector retrieval rely on persisted Chroma data in `backend/chroma_store`.

## API At A Glance

- `GET /api/health/`
- `GET /api/books/`
- `GET /api/books/{id}/`
- `GET /api/books/recommend/{id}/?k=4`
- `POST /api/books/{id}/insights/refresh/`
- `POST /api/books/{id}/reindex/`
- `POST /api/books/upload/?limit=10`
- `POST /api/books/upload/file/` (multipart form upload)
- `POST /api/books/ask/`

Detailed backend docs: `backend/README.md`  
Detailed frontend docs: `frontend/README.md`

## Typical Local Workflow

1. Start backend (`python manage.py runserver`).
2. Start frontend (`npm run dev`).
3. Seed data from `/upload` or `scrape_books`.
4. Open a book and generate insights.
5. Ask questions in the Q&A box and inspect source chunks.

## Notes

- Django is configured for MySQL by default in `backend/config/settings.py`.
- `backend/db.sqlite3` may exist in the repo, but it is not used unless settings are changed.
- The backend enables CORS for `http://localhost:3000` and `http://127.0.0.1:3000`.
