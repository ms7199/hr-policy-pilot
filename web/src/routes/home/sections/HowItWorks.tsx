import { RedlineNote } from "@/components/document/RedlineNote";
import { Part } from "@/components/layout/Part";
import { useInView } from "@/hooks/useInView";

import { STEPS } from "../content";
import { delay } from "../illustrations/delay";

export function HowItWorks() {
  const [ref, inView] = useInView<HTMLOListElement>({ threshold: 0.3 });
  return (
    <Part id="how" no="2" label="How it works" title="Three steps, no training needed.">
      <ol ref={ref} data-in-view={inView} className="grid border-t border-ink md:grid-cols-3">
        {STEPS.map((step, i) => (
          <li
            key={step.title}
            className="rise border-b border-rule py-8 md:border-b-0 md:border-l md:px-8 md:first:border-l-0 md:first:pl-0"
            style={delay(i * 0.15)}
          >
            <span className="font-serif text-5xl font-medium text-ledger">{i + 1}</span>
            <h3 className="mt-4 font-serif text-[1.45rem] font-medium leading-tight tracking-[-0.01em]">
              {step.title}
            </h3>
            <p className="mt-3 max-w-[38ch] text-[15px] text-ink-muted">{step.body}</p>
          </li>
        ))}
      </ol>
      <div className="mt-10 max-w-[60ch]">
        <RedlineNote label="And when the policies don't say?">
          It doesn't guess. It tells the employee the policies don't cover that question, and points
          them to HR.
        </RedlineNote>
      </div>
    </Part>
  );
}
