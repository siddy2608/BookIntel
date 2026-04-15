# Frontend (Next.js 14)

This frontend is the operator UI for BookIntel.
It is an App Router Next.js app that talks to the Django backend through typed helpers in `lib/api.ts`.

## Stack

- Next.js 14 (App Router)
- React 18
- TypeScript
- Tailwind CSS
- `react-dropzone` for file uploads

## Routes

| Route | Purpose |
|---|---|
| `/` | library grid with paginated data from `/api/books/` |
| `/upload` | trigger scraper and upload local text/markdown files |
| `/books/[id]` | detail page, insights refresh, Q&A, recommendations |

## Setup

```powershell
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_BASE=http://localhost:8000/api
```

Run dev server:

```powershell
npm run dev
```

Open `http://localhost:3000`.

## Scripts

- `npm run dev` start local dev server
- `npm run build` production build
- `npm run start` run production build
- `npm run lint` lint code

## API Integration

All backend calls are centralized in `lib/api.ts`:

- typed request/response shapes
- shared `apiFetch` wrapper with error normalization
- `cache: "no-store"` for fresh data during active scraping/upload workflows

Default API base is `http://localhost:8000/api`, overridable with `NEXT_PUBLIC_API_BASE`.

## UI Behavior Details

### Home (`/`)

- server component with `dynamic = "force-dynamic"`
- fetches `listBooks()` and renders `BookCard` tiles
- empty-state prompt shows command to scrape seed data

### Upload (`/upload`)

- supports two ingestion paths:
- scraper trigger with configurable `limit` (1 to 200)
- drag-and-drop file upload (`.txt`, `.md`, `.markdown`, max 1 MB)
- upload result shows created book link and chunk count

### Book Detail (`/books/[id]`)

- server-rendered detail with two parallel fetches:
- `getBook(id)`
- `recommendBooks(id, 4)`
- "Generate insights" calls backend refresh endpoint, then `router.refresh()`
- Q&A box posts to `/books/ask/` scoped to current `book_id`
- answer history is stored per book in `localStorage`

## Components Map

- `components/BookCard.tsx` list tile
- `components/UploadDropzone.tsx` file drop area + upload flow
- `components/InsightsRefreshButton.tsx` insight refresh action
- `components/QABox.tsx` question form, history, source expansion

## Styling Notes

- uses Tailwind utility classes directly in route/component files
- global styles are in `app/globals.css`
- current typography is system-sans based

## Common Issues

Frontend loads but cards are empty:

- confirm backend is running at `http://localhost:8000`
- verify `NEXT_PUBLIC_API_BASE` in `.env.local`
- run scraper or upload at least one book

Upload errors from UI:

- ensure backend endpoint `/api/books/upload/file/` is reachable
- file must be `.txt` or `.md` and under 1 MB
- backend rejects empty files

Insights button fails:

- backend LM Studio integration is unavailable
- start LM Studio and load the model configured in backend `.env`
