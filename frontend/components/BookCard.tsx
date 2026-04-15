import Link from "next/link";

import type { BookListItem } from "@/lib/api";

export function BookCard({ book }: { book: BookListItem }) {
  return (
    <Link
      href={`/books/${book.id}`}
      className="group block rounded-lg border border-slate-200 bg-white p-4 shadow-sm transition hover:border-slate-300 hover:shadow-md"
    >
      {book.cover_url ? (
        // Using plain <img> — covers come from books.toscrape.com.
        // Switching to next/image would require adding that host to next.config.mjs.
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={book.cover_url}
          alt={book.title}
          className="mb-3 aspect-[2/3] w-full rounded bg-slate-100 object-cover"
        />
      ) : (
        <div className="mb-3 flex aspect-[2/3] w-full items-center justify-center rounded bg-slate-100 text-sm text-slate-400">
          No cover
        </div>
      )}
      <h3 className="line-clamp-2 font-semibold text-slate-900 group-hover:text-indigo-600">
        {book.title}
      </h3>
      <div className="mt-2 flex items-center justify-between text-sm text-slate-600">
        <span>★ {book.rating ?? "—"}/5</span>
        <span>£{book.price ?? "—"}</span>
      </div>
      {book.genre && (
        <div className="mt-2 inline-block rounded-full bg-indigo-50 px-2 py-0.5 text-xs text-indigo-700">
          {book.genre}
        </div>
      )}
    </Link>
  );
}
