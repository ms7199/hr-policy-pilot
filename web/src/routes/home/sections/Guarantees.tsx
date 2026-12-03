import { Part } from "@/components/layout/Part";
import { useInView } from "@/hooks/useInView";

import { GUARANTEES } from "../content";
import { delay } from "../illustrations/delay";

export function Guarantees() {
  const [ref, inView] = useInView<HTMLOListElement>({ threshold: 0.2 });
  return (
    <Part id="promises" no="7" label="Our promises" title="What it won't do.">
      <ol ref={ref} data-in-view={inView} className="border-t border-ink">
        {GUARANTEES.map((g, i) => (
          <li
            key={g.promise}
            className="rise grid gap-3 border-b border-rule py-7 md:grid-cols-[3fr_4fr_4fr] md:items-baseline md:gap-12"
            style={delay(i * 0.1)}
          >
            <span className="font-mono text-[13px] text-ink-muted">7.{i + 1}</span>
            <h3 className="font-serif text-[clamp(1.3rem,2.1vw,1.65rem)] font-medium leading-tight tracking-[-0.01em]">
              {g.promise}
            </h3>
            <p className="text-[15px] text-ink-muted">{g.how}</p>
          </li>
        ))}
      </ol>
    </Part>
  );
}
