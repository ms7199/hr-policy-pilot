import type { ReactNode } from "react";

/** An editor's margin note in rust red: "not covered", superseded versions, cautions. */
export function RedlineNote({ label, children }: { label: string; children: ReactNode }) {
  return (
    <aside className="border-l-2 border-redline py-0.5 pl-4 font-serif text-[15px] italic leading-relaxed">
      <span className="mb-2 block font-mono text-[11px] not-italic font-medium uppercase tracking-[0.08em] text-redline">
        {label}
      </span>
      {children}
    </aside>
  );
}
