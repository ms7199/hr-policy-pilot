import { useState } from "react";
import type { ReactNode } from "react";

import { Wordmark } from "@/components/brand/Wordmark";
import { Marker } from "@/components/document/Marker";
import { RedlineNote } from "@/components/document/RedlineNote";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Arrow, Button } from "@/components/ui/Button";

/**
 * Dev-only page (web/PLAN.md §1.5): every token and component in one place.
 * Toggle the theme to check both palettes. Not included in production builds.
 */

const TOKENS = [
  ["paper", "Page background"],
  ["sheet", "Answer page, panels, tables"],
  ["rule", "1px lines"],
  ["rule-strong", "Sheet borders, inputs"],
  ["ink", "Body text"],
  ["ink-muted", "Secondary text"],
  ["ledger", "Primary: buttons, links, focus"],
  ["ledger-hover", "Primary hover"],
  ["marker", "Cited text, selection"],
  ["redline", "Not covered, superseded"],
  ["danger", "Delete, failures"],
  ["ok", "Done, sent"],
] as const;

function Part({ no, title, children }: { no: string; title: string; children: ReactNode }) {
  return (
    <section className="grid gap-6 border-t border-rule py-14 md:grid-cols-[3fr_8fr] md:gap-16">
      <div>
        <p className="font-mono text-[13px] text-ink-muted">§ {no}</p>
        <h2 className="mt-2 font-serif text-2xl font-medium">{title}</h2>
      </div>
      <div>{children}</div>
    </section>
  );
}

export default function Styleguide() {
  const [lit, setLit] = useState(true);

  return (
    <div className="mx-auto max-w-[1180px] px-4 pb-24 sm:px-8 lg:px-12">
      <header className="flex h-[68px] items-center justify-between border-b border-rule">
        <Wordmark />
        <div className="flex items-center gap-4">
          <span className="font-mono text-xs uppercase tracking-[0.06em] text-ink-muted">
            Styleguide · dev only
          </span>
          <ThemeToggle />
        </div>
      </header>

      <Part no="1" title="Colour tokens">
        <ul className="grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-3">
          {TOKENS.map(([name, use]) => (
            <li key={name}>
              <span
                className="block h-14 rounded-sm border border-rule-strong"
                style={{ backgroundColor: `var(--${name})` }}
              />
              <span className="mt-2 block font-mono text-xs">{name}</span>
              <span className="block text-[13px] text-ink-muted">{use}</span>
            </li>
          ))}
        </ul>
      </Part>

      <Part no="2" title="Type">
        <p className="font-mono text-xs text-ink-muted">Newsreader · display</p>
        <p className="mt-1 font-serif text-5xl font-medium leading-[1.05] tracking-[-0.025em]">
          Every answer comes with its page number.
        </p>
        <p className="mt-8 font-mono text-xs text-ink-muted">Newsreader · answer text</p>
        <p className="mt-1 max-w-[68ch] font-serif text-xl leading-[1.65]">
          You can carry unused earned leave into the next year up to a maximum balance of 45 days.
          Anything above 45 days on 31 December lapses.
        </p>
        <p className="mt-8 font-mono text-xs text-ink-muted">Instrument Sans · interface</p>
        <p className="mt-1 text-[15px]">
          Upload a policy, invite employees, and check what was indexed.
        </p>
        <p className="mt-8 font-mono text-xs text-ink-muted">IBM Plex Mono · reference marks</p>
        <p className="mt-1 font-mono text-sm">ZT-HR-002 · v3.0 · §5.1 · p. 4 · req_8f3a2c</p>
      </Part>

      <Part no="3" title="Buttons">
        <div className="flex flex-wrap items-center gap-4">
          <Button>
            Open the demo <Arrow />
          </Button>
          <Button variant="quiet">Set up your company</Button>
          <Button variant="danger">Delete document</Button>
          <Button size="sm" variant="quiet">
            Small
          </Button>
          <Button disabled>Disabled</Button>
        </div>
      </Part>

      <Part no="4" title="Document marks">
        <div className="max-w-[60ch] rounded-sm border border-rule-strong bg-sheet p-6 font-serif text-[15.5px] leading-[1.68]">
          <p>
            Entitlement: 18 working days in a leave year.{" "}
            <Marker lit={lit}>
              Carry forward: unused earned leave is carried forward to the next leave year up to a
              maximum balance of 45 days.
            </Marker>
          </p>
        </div>
        <Button
          size="sm"
          variant="quiet"
          className="mt-4"
          onClick={() => {
            setLit((v) => !v);
          }}
        >
          {lit ? "Clear highlight" : "Draw highlight"}
        </Button>
        <div className="mt-10 max-w-[60ch]">
          <RedlineNote label="Not covered">
            Zentrova's policies don't say how many days of bereavement leave apply in the UAE. Ask
            HR at people@zentrova.example.
          </RedlineNote>
        </div>
        <p className="mt-10 flex flex-wrap gap-x-4 gap-y-1 font-mono text-xs text-ink-muted">
          <span className="text-ok">✓ parsing</span>
          <span className="text-ok">✓ OCR</span>
          <span className="text-ink">chunking</span>
          <span>embedding</span>
        </p>
      </Part>
    </div>
  );
}
