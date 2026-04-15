// Typed wrapper around the Django REST API.
// Every page imports from here — keeps URLs, headers, and types in one place.

export type BookListItem = {
  id: number;
  title: string;
  author: string;
  genre: string;
  rating: number | null;
  price: string | null; // DRF serializes DecimalField as string
  cover_url: string;
  sentiment: string;
  created_at: string;
};

export type BookDetail = BookListItem & {
  stock: number | null;
  description: string;
  body_text: string;
  source_url: string;
  summary: string;
  updated_at: string;
};

export type PaginatedBooks = {
  count: number;
  next: string | null;
  previous: string | null;
  results: BookListItem[];
};

export type Recommendation = {
  id: number;
  title: string;
  genre: string;
  score: number;
};

export type RecommendResponse = {
  book_id: number;
  recommendations: Recommendation[];
};

export type AskSource = {
  index: number;
  chunk_id: string;
  book_id: number;
  title: string;
  chunk_index: number;
  snippet: string;
  similarity: number | null;
};

export type AskResponse = {
  question: string;
  book_id: number | null;
  answer: string;
  sources: AskSource[];
};

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000/api";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    // Disable Next.js data cache: our dev DB changes all the time.
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API ${path} failed (HTTP ${res.status}): ${text}`);
  }
  return res.json() as Promise<T>;
}

export const listBooks = () => apiFetch<PaginatedBooks>("/books/");

export const getBook = (id: number) => apiFetch<BookDetail>(`/books/${id}/`);

export const recommendBooks = (id: number, k = 4) =>
  apiFetch<RecommendResponse>(`/books/recommend/${id}/?k=${k}`);

export const refreshInsights = (id: number) =>
  apiFetch<BookDetail>(`/books/${id}/insights/refresh/`, { method: "POST" });

export const reindexBook = (id: number) =>
  apiFetch<{ book_id: number; title: string; chunks: number }>(
    `/books/${id}/reindex/`,
    { method: "POST" },
  );

export const triggerScrape = (limit = 10) =>
  apiFetch<{
    scraped_limit: number;
    created: number;
    updated: number;
    total: number;
  }>(`/books/upload/?limit=${limit}`, { method: "POST" });

export const askQuestion = (
  question: string,
  bookId?: number,
  k = 4,
) =>
  apiFetch<AskResponse>("/books/ask/", {
    method: "POST",
    body: JSON.stringify({ question, book_id: bookId, k }),
  });

export type UploadFileResponse = {
  id: number;
  title: string;
  author: string;
  chars: number;
  chunks: number;
};

export async function uploadBookFile(
  file: File,
  title?: string,
): Promise<UploadFileResponse> {
  const fd = new FormData();
  fd.append("file", file);
  if (title) fd.append("title", title);

  // NOTE: do NOT set Content-Type — the browser sets it with the correct boundary.
  const res = await fetch(`${API_BASE}/books/upload/file/`, {
    method: "POST",
    body: fd,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Upload failed (HTTP ${res.status}): ${text}`);
  }
  return res.json() as Promise<UploadFileResponse>;
}
