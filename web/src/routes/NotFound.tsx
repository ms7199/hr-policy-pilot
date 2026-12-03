import { Link } from "react-router";

import { Wordmark } from "@/components/brand/Wordmark";

export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-[640px] flex-col justify-center px-4 py-16">
      <Link to="/" aria-label="PolicyPilot home" className="mb-16 self-start no-underline">
        <Wordmark />
      </Link>
      <p className="font-mono text-[13px] text-ink-muted">§ 404</p>
      <h1 className="mt-3 font-serif text-4xl font-medium tracking-[-0.015em]">
        This page isn't in the handbook.
      </h1>
      <p className="mt-4 text-ink-muted">The link may be old, or the page may have moved.</p>
      <Link to="/" className="mt-8 self-start font-medium text-ledger underline underline-offset-4">
        Back to the start
      </Link>
    </main>
  );
}
