import { useId, useState } from "react";
import type { KeyboardEvent } from "react";

import { RedlineNote } from "@/components/document/RedlineNote";
import { Part } from "@/components/layout/Part";
import { cn } from "@/lib/cn";

import { COUNTRY_ANSWERS, COUNTRY_QUESTION, COUNTRY_SOURCE } from "../content";
import type { CountryAnswer } from "../content";

export function Countries() {
  const uid = useId();
  const [activeId, setActiveId] = useState<CountryAnswer["id"]>("in");
  const active = COUNTRY_ANSWERS.find((c) => c.id === activeId) ?? COUNTRY_ANSWERS[0];

  // Arrow keys move between countries, as in any tab list.
  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
    const i = COUNTRY_ANSWERS.findIndex((c) => c.id === activeId);
    const step = event.key === "ArrowRight" ? 1 : -1;
    const next = COUNTRY_ANSWERS[(i + step + COUNTRY_ANSWERS.length) % COUNTRY_ANSWERS.length];
    if (!next) return;
    setActiveId(next.id);
    document.getElementById(`${uid}-tab-${next.id}`)?.focus();
  };

  return (
    <Part
      id="countries"
      no="5"
      label="Your country"
      title="Same question, the right answer for each office."
      lede="Zentrova has offices in India, the UK and the UAE, and some rules differ between them. Each employee gets the rule for where they work, plus the rules that apply company-wide."
    >
      <div className="rounded-sm border border-rule-strong bg-sheet">
        <div
          role="tablist"
          aria-label="Office country"
          className="flex overflow-x-auto border-b border-rule"
        >
          {COUNTRY_ANSWERS.map((c) => {
            const selected = c.id === activeId;
            return (
              <button
                key={c.id}
                id={`${uid}-tab-${c.id}`}
                type="button"
                role="tab"
                aria-selected={selected}
                aria-controls={`${uid}-panel`}
                tabIndex={selected ? 0 : -1}
                onKeyDown={onKeyDown}
                onClick={() => {
                  setActiveId(c.id);
                }}
                className={cn(
                  "-mb-px shrink-0 cursor-pointer border-b-2 px-5 py-4 text-left transition-colors duration-150",
                  selected ? "border-ink" : "border-transparent hover:bg-paper",
                )}
              >
                <span className={cn("block font-medium", !selected && "text-ink-muted")}>
                  {c.label}
                </span>
                <span className="block font-mono text-[11px] text-ink-muted">{c.office}</span>
              </button>
            );
          })}
        </div>

        {active && (
          <div
            id={`${uid}-panel`}
            role="tabpanel"
            aria-labelledby={`${uid}-tab-${active.id}`}
            className="grid gap-6 px-6 py-8 md:grid-cols-[1fr_1.4fr] md:gap-12 md:px-8"
          >
            <div>
              <p className="font-mono text-[11.5px] uppercase tracking-[0.06em] text-ink-muted">
                Employee in {active.label} asks
              </p>
              <h3 className="mt-2 font-serif text-[1.6rem] font-medium leading-tight tracking-[-0.01em]">
                {COUNTRY_QUESTION}
              </h3>
            </div>
            <div key={active.id} className="animate-[stage-in_0.4s_var(--ease-out)]">
              {active.answer ? (
                <>
                  <p className="font-serif text-[1.25rem] leading-[1.6]">
                    {active.answer}
                    <sup className="ml-0.5 font-mono text-[0.6em] text-ledger">1</sup>
                  </p>
                  <p className="mt-4 border-t border-rule pt-3 font-mono text-[12px] text-ink-muted">
                    <span className="text-ledger">1</span> {COUNTRY_SOURCE}
                  </p>
                  <p className="mt-5 text-[14.5px] text-ink-muted">{active.note}</p>
                </>
              ) : (
                <RedlineNote label="Not covered">{active.note}</RedlineNote>
              )}
            </div>
          </div>
        )}
      </div>
    </Part>
  );
}
