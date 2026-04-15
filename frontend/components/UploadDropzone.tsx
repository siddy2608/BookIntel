"use client";

import { useCallback, useState } from "react";
import { useDropzone, type FileRejection } from "react-dropzone";

import { uploadBookFile, type UploadFileResponse } from "@/lib/api";

export function UploadDropzone() {
  const [title, setTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadFileResponse | null>(null);

  const onDrop = useCallback(
    async (accepted: File[], rejected: FileRejection[]) => {
      setError(null);
      setResult(null);

      if (rejected.length > 0) {
        setError(
          rejected
            .map((r) => `${r.file.name}: ${r.errors.map((e) => e.message).join(", ")}`)
            .join("; "),
        );
        return;
      }
      const file = accepted[0];
      if (!file) return;

      setLoading(true);
      try {
        const r = await uploadBookFile(file, title.trim() || undefined);
        setResult(r);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    },
    [title],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "text/plain": [".txt"],
      "text/markdown": [".md", ".markdown"],
    },
    multiple: false,
    maxSize: 1_000_000,
  });

  return (
    <div>
      <label className="mb-2 block text-sm text-slate-700">
        Title (optional)
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Inferred from filename if blank"
          className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-sm"
        />
      </label>

      <div
        {...getRootProps()}
        className={`mt-4 cursor-pointer rounded-lg border-2 border-dashed p-8 text-center transition ${
          isDragActive
            ? "border-indigo-500 bg-indigo-50"
            : "border-slate-300 bg-slate-50 hover:border-slate-400"
        }`}
      >
        <input {...getInputProps()} />
        {isDragActive ? (
          <p className="text-indigo-700">Drop the file here …</p>
        ) : (
          <p className="text-slate-600">
            Drag &amp; drop a <code className="rounded bg-white px-1">.txt</code> or{" "}
            <code className="rounded bg-white px-1">.md</code> file here, or click to
            choose. Max 1&nbsp;MB.
          </p>
        )}
      </div>

      {loading && (
        <p className="mt-3 text-sm text-slate-600">
          Uploading &amp; indexing… (embedding takes a couple seconds)
        </p>
      )}

      {error && (
        <div className="mt-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </div>
      )}

      {result && (
        <div className="mt-3 rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          ✓ Uploaded{" "}
          <a href={`/books/${result.id}`} className="font-semibold underline">
            &ldquo;{result.title}&rdquo;
          </a>{" "}
          — {result.chars.toLocaleString()} chars, {result.chunks} chunks indexed.
        </div>
      )}
    </div>
  );
}
