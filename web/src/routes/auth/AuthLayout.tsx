import type { ReactNode } from "react";
import { Link } from "react-router";

import { Wordmark } from "@/components/brand/Wordmark";
import { Container } from "@/components/layout/Container";
import { ThemeToggle } from "@/components/ThemeToggle";

/** One narrow column on paper: wordmark, a serif heading, the form. */
export function AuthLayout({
  kicker,
  title,
  lede,
  children,
  footer,
}: {
  kicker: string;
  title: string;
  lede?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="border-b border-rule">
        <Container className="flex h-16 items-center justify-between">
          <Link to="/" aria-label="PolicyPilot home" className="no-underline">
            <Wordmark />
          </Link>
          <ThemeToggle />
        </Container>
      </header>
      <main className="mx-auto w-full max-w-[460px] flex-1 px-4 pt-14 pb-20 sm:pt-20">
        <p className="font-mono text-[12px] uppercase tracking-[0.08em] text-ink-muted">{kicker}</p>
        <h1 className="mt-3 font-serif text-[2.4rem] leading-[1.08] font-medium tracking-[-0.02em]">
          {title}
        </h1>
        {lede && <div className="mt-3 text-ink-muted">{lede}</div>}
        <div className="mt-9">{children}</div>
        {footer && (
          <div className="mt-10 border-t border-rule pt-6 text-sm text-ink-muted">{footer}</div>
        )}
      </main>
    </div>
  );
}
