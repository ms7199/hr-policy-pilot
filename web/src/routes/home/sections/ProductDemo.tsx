import { useEffect, useState } from "react";

import { Marker } from "@/components/document/Marker";
import { useInView } from "@/hooks/useInView";
import { useReducedMotion } from "@/hooks/useReducedMotion";
import { cn } from "@/lib/cn";

import { DEMO } from "../content";

/*
 * A looping preview of the product: the question is typed, the answer appears with a
 * footnote, then the policy page slides in with the cited lines marked.
 * It starts on the finished frame, so the first thing a visitor sees is complete.
 * Reduced-motion users get that finished frame only. Anyone can pause it.
 */

const PHASES = ["reset", "typing", "asked", "checking", "answered", "sourced"] as const;
type Phase = (typeof PHASES)[number];

const HOLD_MS: Record<Exclude<Phase, "typing">, number> = {
  reset: 600,
  asked: 500,
  checking: 1400,
  answered: 1000,
  sourced: 6000,
};
const NEXT: Record<Exclude<Phase, "typing">, Phase> = {
  reset: "typing",
  asked: "checking",
  checking: "answered",
  answered: "sourced",
  sourced: "reset",
};
const TYPE_MS = 42;

export function ProductDemo() {
  const [ref, inView] = useInView<HTMLElement>({ threshold: 0.4 });
  const reduced = useReducedMotion();
  const [paused, setPaused] = useState(false);
  const [phase, setPhase] = useState<Phase>("sourced");
  const [typed, setTyped] = useState(DEMO.question.length);

  const running = inView && !paused && !reduced;

  useEffect(() => {
    if (!running) return;
    if (phase === "typing") {
      // Pausing mid-question restarts the typing; that's fine for a preview.
      let count = 0;
      const timer = setInterval(() => {
        count += 1;
        setTyped(count);
        if (count >= DEMO.question.length) {
          clearInterval(timer);
          setPhase("asked");
        }
      }, TYPE_MS);
      return () => {
        clearInterval(timer);
      };
    }
    const timer = setTimeout(() => {
      if (phase === "reset") setTyped(0);
      setPhase(NEXT[phase]);
    }, HOLD_MS[phase]);
    return () => {
      clearTimeout(timer);
    };
  }, [running, phase]);

  const reached = (p: Phase) => PHASES.indexOf(phase) >= PHASES.indexOf(p);
  const hidden = phase === "reset";
  const asked = reached("asked") && !hidden;
  const inputText = phase === "typing" ? DEMO.question.slice(0, typed) : "";

  return (
    <figure ref={ref} className="mt-14 md:mt-20">
      <div className="overflow-hidden rounded-md border border-rule-strong bg-sheet">
        {/* window bar */}
        <div className="flex items-center justify-between gap-4 border-b border-rule px-4 py-2.5">
          <span className="flex items-center gap-3">
            <span className="font-serif text-[15px] font-semibold">
              <span className="mr-1 font-mono text-ledger">§</span>PolicyPilot
            </span>
            <span className="hidden font-mono text-[11px] text-ink-muted sm:inline">
              {DEMO.company}
            </span>
          </span>
          <span className="font-mono text-[11px] text-ink-muted">{DEMO.asker}</span>
        </div>

        <div
          aria-hidden="true"
          className={cn(
            "grid min-h-[380px] transition-opacity duration-500 md:grid-cols-[1.05fr_1fr]",
            hidden && "opacity-0",
          )}
        >
          {/* the question and answer */}
          <div className="flex flex-col p-6 md:p-8">
            <div className="flex-1">
              <p
                className={cn(
                  "font-serif text-[1.45rem] leading-tight font-medium tracking-[-0.01em] transition-all duration-400",
                  asked ? "translate-y-0 opacity-100" : "translate-y-2 opacity-0",
                )}
              >
                {DEMO.question}
              </p>

              <div
                className={cn(
                  "mt-4 transition-opacity duration-300",
                  reached("checking") && !reached("answered") ? "opacity-100" : "opacity-0",
                  reached("answered") && "hidden",
                )}
              >
                <p className="font-mono text-xs text-ink-muted">{DEMO.checking}</p>
                <span className="mt-2 block h-px w-full bg-rule">
                  <span
                    className={cn(
                      "block h-px bg-ledger transition-[width] ease-out",
                      reached("checking") ? "w-full duration-[1300ms]" : "w-0 duration-0",
                    )}
                  />
                </span>
              </div>

              <div
                className={cn(
                  "transition-all duration-500",
                  reached("answered") ? "translate-y-0 opacity-100" : "translate-y-2 opacity-0",
                )}
              >
                <p className="mt-4 font-serif text-[1.15rem] leading-[1.6]">
                  {DEMO.answer}
                  <sup
                    className={cn(
                      "ml-0.5 rounded-xs px-0.5 font-mono text-[0.65em] text-ledger transition-colors duration-300",
                      reached("sourced") && "bg-marker",
                    )}
                  >
                    1
                  </sup>
                </p>
                <p className="mt-4 border-t border-rule pt-2.5 font-mono text-[11.5px] text-ink-muted">
                  <span className="text-ledger">1</span> {DEMO.source}
                </p>
              </div>
            </div>

            {/* the ask box */}
            <div className="mt-8 flex items-center gap-3 rounded-sm border border-rule-strong bg-paper px-3 py-2.5">
              <span className="min-w-0 flex-1 truncate text-[14px]">
                {inputText ? (
                  <>
                    {inputText}
                    <span className="ml-px inline-block h-[1.05em] w-px translate-y-[2px] bg-ink" />
                  </>
                ) : (
                  <span className="text-ink-muted">{DEMO.placeholder}</span>
                )}
              </span>
              <span className="rounded-xs bg-ledger px-3 py-1.5 text-[13px] font-medium text-on-ledger">
                Ask
              </span>
            </div>
          </div>

          {/* the source page */}
          <div className="border-t border-rule bg-paper p-5 md:border-t-0 md:border-l md:p-6">
            <div
              className={cn(
                "h-full rounded-sm border border-rule-strong bg-sheet transition-all duration-500 ease-out",
                reached("sourced") ? "translate-x-0 opacity-100" : "translate-x-6 opacity-0",
              )}
            >
              <p className="border-b border-rule px-4 py-2.5 font-mono text-[11px] text-ink-muted">
                {DEMO.source}
              </p>
              <div className="space-y-2.5 px-4 py-4 font-serif text-[14.5px] leading-[1.6]">
                <p className="font-sans text-[13.5px] font-semibold">{DEMO.sourceHeading}</p>
                <p className="text-ink-muted">{DEMO.sourceBefore}</p>
                <p>
                  <Marker lit={reached("sourced")}>{DEMO.sourceCited}</Marker>
                </p>
                <p className="text-ink-muted">{DEMO.sourceAfter}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <figcaption className="mt-3 flex flex-wrap items-center justify-between gap-3 font-mono text-[11.5px] text-ink-muted">
        <span>
          Preview: an employee in Bengaluru asks about leave. The answer shows its source, and the
          policy page opens at the exact lines.
        </span>
        {!reduced && (
          <button
            type="button"
            onClick={() => {
              setPaused((p) => !p);
            }}
            className="cursor-pointer text-ledger underline-offset-4 hover:underline"
          >
            {paused ? "Play preview" : "Pause preview"}
          </button>
        )}
      </figcaption>
    </figure>
  );
}
