import { useEffect, useState } from "react";

import { Marker } from "@/components/document/Marker";
import { RedlineNote } from "@/components/document/RedlineNote";
import { Part } from "@/components/layout/Part";
import { useInView } from "@/hooks/useInView";
import { cn } from "@/lib/cn";

import { SPECIMEN } from "../content";

export function Specimen() {
  const [ref, inView] = useInView<HTMLDivElement>({ threshold: 0.35 });
  const [active, setActive] = useState<number | null>(null);

  // Light the first footnote once the specimen scrolls into view, until the reader points at one.
  useEffect(() => {
    if (!inView) return;
    const timer = setTimeout(() => {
      setActive((current) => current ?? 1);
    }, 400);
    return () => {
      clearTimeout(timer);
    };
  }, [inView]);

  const point = (n: number) => () => {
    setActive(n);
  };

  return (
    <Part
      id="example"
      no="4"
      label="An example"
      title="An answer you can check."
      lede="A real page from Zentrova's leave policy, and the answer an employee in India gets. Point at a footnote to see the exact lines it comes from."
    >
      <div ref={ref} className="grid items-start gap-10 lg:grid-cols-2 lg:gap-14">
        {/* the policy page, with the superseded version tucked behind */}
        <div className="relative pt-5 pr-5">
          <div
            aria-hidden="true"
            className="absolute inset-[0_0_28px_20px] rounded-sm border border-dashed border-rule-strong bg-sheet"
          >
            <span className="absolute -top-px right-4 -translate-y-full py-1.5 font-mono text-[11px] text-redline">
              <s>v2.1</s> · superseded 1 Jan 2026
            </span>
          </div>
          <article
            aria-label={`Policy excerpt: ${SPECIMEN.docCode} ${SPECIMEN.version}, section 5.1`}
            className="relative rounded-sm border border-rule-strong bg-sheet"
          >
            <div className="flex flex-wrap justify-between gap-3 border-b border-rule px-5 py-3.5 font-mono text-[11.5px] text-ink-muted">
              <span>
                <b className="font-medium text-ink">{SPECIMEN.docCode}</b> · {SPECIMEN.docTitle}
              </span>
              <span>
                {SPECIMEN.version} · {SPECIMEN.effective}
              </span>
            </div>
            <div className="px-6 pt-6 pb-7 font-serif text-[15.5px] leading-[1.68]">
              <h3 className="font-sans text-[15px] font-semibold">{SPECIMEN.part}</h3>
              <p className="text-ink-muted italic">{SPECIMEN.applies}</p>
              <h4 className="mt-4 mb-2 font-sans text-[14.5px] font-semibold">
                {SPECIMEN.section}
              </h4>
              <ul className="list-disc space-y-2 pl-5 marker:text-ink-muted">
                {SPECIMEN.bullets.map((bullet) => (
                  <li key={bullet.text}>
                    {bullet.cite === null ? (
                      bullet.text
                    ) : (
                      <Marker lit={active === bullet.cite}>{bullet.text}</Marker>
                    )}
                  </li>
                ))}
              </ul>
            </div>
            <div className="flex justify-between gap-3 border-t border-rule px-5 py-2.5 font-mono text-[11px] text-ink-muted">
              <span>Internal · printed copies are uncontrolled</span>
              <span>{SPECIMEN.pages}</span>
            </div>
          </article>
        </div>

        {/* the answer */}
        <div className="pt-5">
          <span className="mb-5 inline-flex items-center gap-2 rounded-full border border-rule px-3 py-1.5 font-mono text-xs text-ink-muted">
            <span aria-hidden="true" className="size-1.5 rounded-full bg-ledger" />
            Answering for India + company-wide
          </span>
          <h3 className="font-serif text-[clamp(1.5rem,2.4vw,1.9rem)] font-medium leading-[1.2] tracking-[-0.01em]">
            {SPECIMEN.question}
          </h3>
          <p className="mt-5 max-w-[68ch] font-serif text-[1.2rem] leading-[1.65]">
            {SPECIMEN.answer.map((part) => (
              <span key={part.cite}>
                {part.text}
                <button
                  type="button"
                  onMouseEnter={point(part.cite)}
                  onFocus={point(part.cite)}
                  onClick={point(part.cite)}
                  aria-pressed={active === part.cite}
                  aria-label={`Footnote ${part.cite}: show the cited lines`}
                  className={cn(
                    "ml-px cursor-pointer px-px align-super font-mono text-[0.62em] font-medium text-ledger",
                    active === part.cite && "underline underline-offset-2",
                  )}
                >
                  {part.cite}
                </button>{" "}
              </span>
            ))}
          </p>
          <ol className="mt-6 border-t border-rule-strong pt-3 text-[13.5px]">
            {SPECIMEN.answer.map((part) => (
              <li
                key={part.cite}
                className={cn(
                  "grid grid-cols-[22px_1fr] rounded-xs py-1.5 transition-colors duration-200",
                  active === part.cite && "bg-marker",
                )}
              >
                <span className="pl-1.5 font-mono text-xs text-ledger">{part.cite}</span>
                <span className="font-mono text-[12.5px]">
                  <span className="font-sans text-[13.5px]">{SPECIMEN.docTitle}</span>
                  <br />
                  {SPECIMEN.footnote}
                </span>
              </li>
            ))}
          </ol>
          <div className="mt-8">
            <RedlineNote label="Margin note">
              The old Leave Policy <s className="decoration-redline">v2.1</s> allowed only 30 days.
              It was replaced on 1 January 2026, so it is no longer used for answers.
            </RedlineNote>
          </div>
        </div>
      </div>
    </Part>
  );
}
