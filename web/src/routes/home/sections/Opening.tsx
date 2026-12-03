import { CountUp } from "@/components/CountUp";
import { Container } from "@/components/layout/Container";
import { Arrow } from "@/components/ui/Button";
import { buttonClasses } from "@/components/ui/buttonStyles";

import { env } from "@/env";
import { DemoLogin } from "@/routes/auth/DemoLogin";

import { FACTS, SNAPSHOT_NOTE } from "../content";
import { ProductDemo } from "./ProductDemo";

export function Opening() {
  return (
    <section id="top" aria-labelledby="opening-title" className="pt-16 pb-14 md:pt-28 md:pb-20">
      <Container>
        <div className="grid items-end gap-12 md:grid-cols-[8fr_3fr] md:gap-20">
          <div>
            <h1
              id="opening-title"
              className="max-w-[13ch] font-serif text-[clamp(2.6rem,6.4vw,5.25rem)] font-medium leading-[1.02] tracking-[-0.025em]"
            >
              Every answer comes with its <span className="headline-marker">page&nbsp;number.</span>
            </h1>
            <p className="mt-7 max-w-[56ch] text-[clamp(1.05rem,1.4vw,1.2rem)] leading-relaxed text-ink-muted">
              PolicyPilot answers your employees' HR questions{" "}
              <strong className="font-medium text-ink">from your own policies</strong>, for their
              own country, and shows exactly where each answer comes from. When the policies don't
              cover something, it says so and points to HR.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-x-6 gap-y-4">
              <a href="#how" className={buttonClasses("primary")}>
                See how it works <Arrow />
              </a>
              <a
                href="#try"
                className="border-b border-current pb-px font-medium text-ledger no-underline"
              >
                Try a question
              </a>
            </div>
            {env.VITE_DEMO_LOGIN && (
              <div className="mt-10 max-w-[560px]">
                <p className="mb-3 font-mono text-[11.5px] uppercase tracking-[0.06em] text-ink-muted">
                  Or open the demo company, no sign-up needed
                </p>
                <DemoLogin layout="inline" />
              </div>
            )}
          </div>

          <aside
            aria-label="Who it is for"
            className="border-l border-rule-strong py-1 pl-5 text-sm leading-relaxed text-ink-muted"
          >
            <span className="mb-3 block font-mono text-[11px] font-medium uppercase tracking-[0.08em] text-ink">
              Two desks
            </span>
            <p>
              <strong className="font-medium text-ink">HR</strong> keeps every policy in one place:
              upload, update, retire.
            </p>
            <p className="mt-3">
              <strong className="font-medium text-ink">Employees</strong> ask questions and get
              answers they can check, for India, the UK or the UAE.
            </p>
          </aside>
        </div>

        <ProductDemo />

        <dl className="mt-16 grid border-t border-ink sm:grid-cols-3">
          {FACTS.map((fact) => (
            <div
              key={fact.label}
              className="flex flex-col border-b border-rule py-5 pr-4 sm:border-b-0"
            >
              <dt className="order-2 mt-1 text-[13px] text-ink-muted">{fact.label}</dt>
              <dd className="font-serif text-4xl font-medium tracking-[-0.02em]">
                <CountUp value={fact.value} />
              </dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 font-mono text-[11.5px] text-ink-muted">{SNAPSHOT_NOTE}</p>
      </Container>
    </section>
  );
}
