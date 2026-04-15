"use client";

import { useEffect, useState } from "react";

import { askQuestion, type AskSource } from "@/lib/api";

type HistoryItem = {
  id: string;
  question: string;
  answer: string;
  sources: AskSource[];
};

const KEY = (bookId: number) => `qa-history-${bookId}`;

export function QABox({ bookId }: { bookId: number }) {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(false);

  // Load history from localStorage after mount.
  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(KEY(bookId));
      if (raw) setHistory(JSON.parse(raw) as HistoryItem[]);
    } catch {
      // localStorage unavailable or corrupt — just ignore.
    }
    setHydrated(true);
  }, [bookId]);

  // Persist whenever history changes (but only after hydration).
  useEffect(() => {
    if (!hydrated) return;
    try {
      window.localStorage.setItem(KEY(bookId), JSON.stringify(history));
    } catch {
      // quota exceeded / privacy mode — silently skip
    }
  }, [history, bookId, hydrated]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = question.trim();
    if (!q || loading) return;
    setLoading(true);
    setError(null);
    try {
      const r = await askQuestion(q, bookId);
      const item: HistoryItem = {
        id: Date.now().toString(),
        question: q,
        answer: r.answer,
        sources: r.sources,
      };
      setHistory((prev) => [item, ...prev]);
      setQuestion("");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  function clearHistory() {
    setHistory([]);
  }

  return (
    <div>
      <form onSubmit={onSubmit} className="flex gap-2">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about this book…"
          disabled={loading}
          className="flex-1 rounded border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none disabled:bg-slate-50"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="rounded bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? "Asking…" : "Ask"}
        </button>
      </form>

      {error && (
        <div className="mt-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </div>
      )}

      {hydrated && history.length > 0 && (
        <div className="mt-4 flex items-center justify-between text-xs">
          <span className="text-slate-500">
            {history.length} question{history.length === 1 ? "" : "s"} in local history
          </span>
          <button
            onClick={clearHistory}
            className="text-slate-500 hover:text-red-600"
          >
            Clear
          </button>
        </div>
      )}

      <ul className="mt-4 space-y-4">
        {history.map((item) => (
          <QAItem key={item.id} item={item} />
        ))}
      </ul>
    </div>
  );
}

function QAItem({ item }: { item: HistoryItem }) {
  const [showSources, setShowSources] = useState(false);

  // Turn "[1]", "[2]" in the answer text into clickable superscripts.
  const rendered = item.answer.split(/(\[\d+\])/g).map((part, i) => {
    const m = part.match(/^\[(\d+)\]$/);
    if (!m) return <span key={i}>{part}</span>;
    return (
      <sup key={i}>
        <button
          onClick={() => setShowSources(true)}
          className="ml-0.5 rounded bg-indigo-100 px-1 text-xs font-medium text-indigo-700 hover:bg-indigo-200"
        >
          [{m[1]}]
        </button>
      </sup>
    );
  });

  return (
    <li className="rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-sm font-semibold text-slate-900">Q: {item.question}</p>
      <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-700">
        {rendered}
      </p>
      {item.sources.length > 0 && (
        <div className="mt-3">
          <button
            onClick={() => setShowSources((v) => !v)}
            className="text-xs text-indigo-600 hover:text-indigo-800"
          >
            {showSources ? "Hide" : "Show"} {item.sources.length} source
            {item.sources.length === 1 ? "" : "s"}
          </button>
          {showSources && (
            <ul className="mt-2 space-y-2 text-xs">
              {item.sources.map((s) => (
                <li key={s.chunk_id} className="rounded bg-slate-50 p-2">
                  <div className="mb-1 flex flex-wrap items-center gap-x-2 text-slate-500">
                    <span className="font-mono text-indigo-700">[{s.index}]</span>
                    <span className="font-medium text-slate-700">{s.title}</span>
                    <span>· chunk {s.chunk_index}</span>
                    {s.similarity !== null && (
                      <span>· sim {s.similarity.toFixed(2)}</span>
                    )}
                  </div>
                  <p className="text-slate-600">{s.snippet}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </li>
  );
}
