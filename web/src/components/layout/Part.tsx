import type { ReactNode } from "react";

import { Container } from "./Container";

/**
 * A numbered section, set like a chapter of a handbook: "§ 3  How it works".
 * The heading column sits left of the content on wide screens.
 */
export function Part({
  id,
  no,
  label,
  title,
  lede,
  children,
}: {
  id: string;
  no: string;
  label: string;
  title: string;
  lede?: ReactNode;
  children: ReactNode;
}) {
  const headingId = `${id}-title`;
  return (
    <section
      id={id}
      aria-labelledby={headingId}
      className="scroll-mt-20 border-t border-rule py-16 md:py-24"
    >
      <Container>
        <div className="mb-10 grid gap-4 md:mb-14 md:grid-cols-[3fr_8fr] md:gap-16 md:items-baseline">
          <p className="font-mono text-[13px] tracking-[0.04em] text-ink-muted">
            § {no}&nbsp;&nbsp;{label}
          </p>
          <div>
            <h2
              id={headingId}
              className="max-w-[24ch] font-serif text-[clamp(1.9rem,3.4vw,2.75rem)] font-medium leading-[1.1] tracking-[-0.015em]"
            >
              {title}
            </h2>
            {lede && <div className="mt-4 max-w-[60ch] text-ink-muted">{lede}</div>}
          </div>
        </div>
        {children}
      </Container>
    </section>
  );
}
