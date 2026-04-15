import type { Metadata } from "next";
import Link from "next/link";

import "./globals.css";

export const metadata: Metadata = {
  title: "Book Intelligence",
  description: "AI-powered book intelligence platform",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <nav className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
            <Link href="/" className="text-lg font-bold tracking-tight">
              📚 BookIntel
            </Link>
            <div className="flex items-center gap-4 text-sm">
              <Link
                href="/"
                className="text-slate-700 hover:text-indigo-600"
              >
                Library
              </Link>
              <Link
                href="/upload"
                className="text-slate-700 hover:text-indigo-600"
              >
                Upload
              </Link>
            </div>
          </div>
        </nav>
        {children}
      </body>
    </html>
  );
}
