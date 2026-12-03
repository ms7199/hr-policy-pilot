import { Part } from "@/components/layout/Part";
import { useInView } from "@/hooks/useInView";

import { AUDIENCES } from "../content";
import { delay } from "../illustrations/delay";

export function Audiences() {
  const [ref, inView] = useInView<HTMLDivElement>({ threshold: 0.25 });
  return (
    <Part id="benefits" no="6" label="Who it helps" title="Less searching, fewer repeat questions.">
      <div ref={ref} data-in-view={inView} className="grid border-t border-ink md:grid-cols-3">
        {AUDIENCES.map((group, i) => (
          <section
            key={group.who}
            aria-label={group.who}
            className="rise border-b border-rule py-8 md:border-b-0 md:border-l md:px-8 md:first:border-l-0 md:first:pl-0"
            style={delay(i * 0.15)}
          >
            <h3 className="font-serif text-[1.45rem] font-medium tracking-[-0.01em]">
              {group.who}
            </h3>
            <ul className="mt-4 space-y-3 text-[15px]">
              {group.gets.map((item) => (
                <li key={item} className="grid grid-cols-[18px_1fr] text-ink-muted">
                  <span aria-hidden="true" className="text-ledger">
                    —
                  </span>
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </Part>
  );
}
