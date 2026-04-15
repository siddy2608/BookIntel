import Link from "next/link";
import { notFound } from "next/navigation";

import { InsightsRefreshButton } from "@/components/InsightsRefreshButton";
import { QABox } from "@/components/QABox";
import { getBook, recommendBooks } from "@/lib/api";

export const dynamic = "force-dynamic";

const SENTIMENT_COLOR: Record<string, string> = {
  positive: "bg-emerald-50 text-emerald-700",
  neutral: "bg-yellow-50 text-yellow-800",
  negative: "bg-red-50 text-red-700",
};

function Pill({
  children,
  color = "bg-slate-100 text-slate-700",
}: {
  children: React.ReactNode;
  color?: string;
}) {
  return (
    <span className={`rounded-full px-2.5 py-0.5 text-xs ${color}`}>
      {children}
    </span>
  );
}

export default async function BookDetail({
  params,
}: {
  params: { id: string };
}) {
  const id = Number(params.id);
  if (!Number.isFinite(id) || id < 1) notFound();

  let book, recs;
  try {
    // Parallel: one round-trip each, both start simultaneously.
    [book, recs] = await Promise.all([
      getBook(id),
      recommendBooks(id, 4).catch(() => ({
        book_id: id,
        recommendations: [],
      })),
    ]);
  } catch {
    notFound();
  }

  const isUpload = book.source_url.startsWith("upload://");

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <Link
        href="/"
        className="mb-4 inline-block text-sm text-slate-600 hover:text-indigo-600"
      >
        ← Back to library
      </Link>

      {/* Header: cover + title + metadata */}
      <div className="mb-8 flex flex-col gap-6 md:flex-row">
        {book.cover_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={book.cover_url}
            alt={book.title}
            className="w-40 self-start rounded shadow-md"
          />
        ) : (
          <div className="flex h-60 w-40 items-center justify-center rounded bg-slate-100 text-sm text-slate-400">
            No cover
          </div>
        )}

        <div className="flex-1">
          <h1 className="text-3xl font-bold text-slate-900">{book.title}</h1>
          {book.author && (
            <p className="mt-1 text-slate-600">by {book.author}</p>
          )}

          <div className="mt-3 flex flex-wrap gap-2">
            {book.rating !== null && <Pill>★ {book.rating}/5</Pill>}
            {book.price && <Pill>£{book.price}</Pill>}
            {book.stock !== null && <Pill>Stock: {book.stock}</Pill>}
            {book.genre && (
              <Pill color="bg-indigo-50 text-indigo-700">{book.genre}</Pill>
            )}
            {book.sentiment && (
              <Pill color={SENTIMENT_COLOR[book.sentiment] ?? ""}>
                {book.sentiment}
              </Pill>
            )}
            {isUpload && (
              <Pill color="bg-purple-50 text-purple-700">Uploaded</Pill>
            )}
          </div>
        </div>
      </div>

      {/* AI Summary + description */}
      <section className="mb-8 rounded-lg border border-slate-200 bg-white p-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-900">AI Summary</h2>
          <InsightsRefreshButton
            bookId={book.id}
            hasSummary={!!book.summary}
          />
        </div>
        {book.summary ? (
          <p className="text-sm leading-relaxed text-slate-700">
            {book.summary}
          </p>
        ) : (
          <p className="text-sm italic text-slate-500">
            No AI summary yet. Click &ldquo;Generate insights&rdquo; to create
            one (runs 3 LLM calls via LM Studio).
          </p>
        )}

        {book.description && (
          <div className="mt-6">
            <h3 className="mb-2 text-sm font-semibold text-slate-700">
              Description
            </h3>
            <p className="whitespace-pre-line text-sm text-slate-600">
              {book.description}
            </p>
          </div>
        )}
      </section>

      {/* Q&A */}
      <section className="mb-8">
        <h2 className="mb-3 text-xl font-semibold text-slate-900">
          Ask this book
        </h2>
        <QABox bookId={book.id} />
      </section>

      {/* Similar books */}
      {recs.recommendations.length > 0 && (
        <section>
          <h2 className="mb-3 text-xl font-semibold text-slate-900">
            Similar books
          </h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
            {recs.recommendations.map((r) => (
              <Link
                key={r.id}
                href={`/books/${r.id}`}
                className="block rounded border border-slate-200 bg-white p-3 transition hover:border-slate-300 hover:shadow-sm"
              >
                <h3 className="line-clamp-2 text-sm font-medium text-slate-900">
                  {r.title}
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  similarity {r.score.toFixed(2)}
                  {r.genre && <> · {r.genre}</>}
                </p>
              </Link>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
