import { BookCard } from "@/components/BookCard";
import { listBooks } from "@/lib/api";

// Don't cache this page — our library changes with every scrape.
export const dynamic = "force-dynamic";

export default async function HomePage() {
  const { count, results } = await listBooks();

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="mb-1 text-2xl font-bold text-slate-900">Library</h1>
      <p className="mb-6 text-sm text-slate-600">
        {count} book{count === 1 ? "" : "s"} in the collection
      </p>

      {results.length === 0 ? (
        <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-slate-500">
          No books yet. Run <code className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">python manage.py scrape_books --limit 10</code> in the backend.
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
          {results.map((b) => (
            <BookCard key={b.id} book={b} />
          ))}
        </div>
      )}
    </main>
  );
}
