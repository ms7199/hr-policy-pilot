import { useState } from "react";

import { RedlineNote } from "@/components/document/RedlineNote";
import { Part } from "@/components/layout/Part";
import { cn } from "@/lib/cn";

import { SAMPLE_QUESTIONS } from "../content";

export function TryIt() {
  const [activeId, setActiveId] = useState(SAMPLE_QUESTIONS[0]?.id ?? "");
  const active = SAMPLE_QUESTIONS.find((q) => q.id === activeId) ?? SAMPLE_QUESTIONS[0];

  return (
    <Part
      id="try"
      no="3"
      label="Try it"
      title="Pick a question an employee might ask."
      lede="Real questions about Zentrova's policies, across leave, travel, working hours and exits, in different countries. Each answer shows where it comes from."
    >
      <div className="grid gap-8 lg:grid-cols-[5fr_7fr] lg:gap-12">
        <ul aria-label="Sample questions" className="border-t border-ink">
          {SAMPLE_QUESTIONS.map((q) => {
            const selected = q.id === activeId;
            return (
              <li key={q.id} className="border-b border-rule">
                <button
                  type="button"
                  aria-pressed={selected}
                  onClick={() => {
                    setActiveId(q.id);
                  }}
                  className={cn(
                    "grid w-full cursor-pointer grid-cols-[1fr_auto] items-baseline gap-4 px-2 py-3.5 text-left transition-colors duration-150",
                    selected ? "bg-sheet" : "hover:bg-sheet",
                  )}
                >
                  <span
                    className={cn(
                      "text-[15px]",
                      selected ? "font-medium text-ink" : "text-ink-muted",
                    )}
                  >
                    {selected && (
                      <span aria-hidden="true" className="mr-2 text-ledger">
                        →
                      </span>
                    )}
                    {q.question}
                  </span>
                  <span className="font-mono text-[11px] whitespace-nowrap text-ink-muted">
                    {q.country}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>

        {active && (
          <article
            key={active.id}
            aria-live="polite"
            aria-label="Answer"
            className="animate-[stage-in_0.4s_var(--ease-out)] self-start rounded-sm border border-rule-strong bg-sheet"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-rule px-5 py-3">
              <span className="inline-flex items-center gap-2 font-mono text-[11.5px] text-ink-muted">
                <span aria-hidden="true" className="size-1.5 rounded-full bg-ledger" />
                {active.country === "All offices"
                  ? "Applies to every office"
                  : `Answering for ${active.country}`}
              </span>
              <span className="font-mono text-[11px] text-ink-muted">Sample answer</span>
            </div>
            <div className="px-5 pt-5 pb-6 md:px-7 md:pt-6 md:pb-7">
              <h3 className="font-serif text-[1.5rem] leading-tight font-medium tracking-[-0.01em]">
                {active.question}
              </h3>
              {active.answer && active.source ? (
                <>
                  <p className="mt-4 font-serif text-[1.18rem] leading-[1.62]">
                    {active.answer}
                    <sup className="ml-0.5 font-mono text-[0.62em] text-ledger">1</sup>
                  </p>
                  <p className="mt-5 border-t border-rule pt-3 font-mono text-[12px] text-ink-muted">
                    <span className="text-ledger">1</span> {active.source}
                  </p>
                  {active.note && (
                    <div className="mt-6">
                      <RedlineNote label="Margin note">{active.note}</RedlineNote>
                    </div>
                  )}
                </>
              ) : (
                <div className="mt-5">
                  <RedlineNote label="Not covered">{active.note}</RedlineNote>
                </div>
              )}
            </div>
          </article>
        )}
      </div>
    </Part>
  );
}
