"use client";

import { useState } from "react";

import { UploadDropzone } from "@/components/UploadDropzone";
import { triggerScrape } from "@/lib/api";

export default function UploadPage() {
  const [limit, setLimit] = useState(5);
  const [scrapeLoading, setScrapeLoading] = useState(false);
  const [scrapeStatus, setScrapeStatus] = useState<string | null>(null);
  const [scrapeError, setScrapeError] = useState<string | null>(null);

  async function onScrape() {
    setScrapeLoading(true);
    setScrapeStatus(null);
    setScrapeError(null);
    try {
      const r = await triggerScrape(limit);
      setScrapeStatus(
        `Scraped ${r.total} books (created=${r.created}, updated=${r.updated})`,
      );
    } catch (e) {
      setScrapeError(e instanceof Error ? e.message : String(e));
    } finally {
      setScrapeLoading(false);
    }
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Add Books</h1>

      <section className="mb-8 rounded-lg border border-slate-200 bg-white p-6">
        <h2 className="mb-1 text-lg font-semibold text-slate-900">
          Scrape from books.toscrape.com
        </h2>
        <p className="mb-4 text-sm text-slate-600">
          Pulls the first N books from the public sandbox catalog and upserts
          them into the database (idempotent — re-running just refreshes).
        </p>

        <div className="flex items-center gap-3">
          <label className="text-sm text-slate-700">
            Limit:
            <input
              type="number"
              min={1}
              max={200}
              value={limit}
              onChange={(e) =>
                setLimit(Math.max(1, Math.min(200, Number(e.target.value) || 1)))
              }
              className="ml-2 w-20 rounded border border-slate-300 px-2 py-1 text-sm"
            />
          </label>
          <button
            onClick={onScrape}
            disabled={scrapeLoading}
            className="rounded bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {scrapeLoading ? "Scraping…" : "Run scrape"}
          </button>
        </div>

        {scrapeStatus && (
          <div className="mt-3 rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
            ✓ {scrapeStatus}
          </div>
        )}
        {scrapeError && (
          <div className="mt-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
            ✗ {scrapeError}
          </div>
        )}
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-6">
        <h2 className="mb-1 text-lg font-semibold text-slate-900">
          Upload a book text file
        </h2>
        <p className="mb-4 text-sm text-slate-600">
          Drop a <code className="rounded bg-slate-100 px-1">.txt</code> or{" "}
          <code className="rounded bg-slate-100 px-1">.md</code> file. It&rsquo;ll be
          saved to the library, chunked, embedded, and indexed for Q&amp;A.
        </p>

        <UploadDropzone />
      </section>
    </main>
  );
}
