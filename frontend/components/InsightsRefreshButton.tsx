"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { refreshInsights } from "@/lib/api";

export function InsightsRefreshButton({
  bookId,
  hasSummary,
}: {
  bookId: number;
  hasSummary: boolean;
}) {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onClick() {
    setLoading(true);
    setError(null);
    try {
      await refreshInsights(bookId);
      // Re-runs the server component with fresh data — no full page reload.
      router.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <button
        onClick={onClick}
        disabled={loading}
        className="rounded bg-slate-100 px-3 py-1 text-sm text-slate-700 transition hover:bg-slate-200 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading
          ? "Running 3 LLM calls…"
          : hasSummary
          ? "Refresh insights"
          : "Generate insights"}
      </button>
      {error && (
        <div className="mt-2 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </div>
      )}
    </div>
  );
}
