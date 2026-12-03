import { useEffect, useState } from "react";

import { useInView } from "@/hooks/useInView";
import { useReducedMotion } from "@/hooks/useReducedMotion";

const DURATION_MS = 1100;
const format = new Intl.NumberFormat("en-GB");

/**
 * A number that counts up once when it scrolls into view.
 * Screen readers and reduced-motion users get the final value straight away.
 */
export function CountUp({ value, className }: { value: number; className?: string }) {
  const [ref, inView] = useInView<HTMLSpanElement>({ threshold: 0.6 });
  const reduced = useReducedMotion();
  const [shown, setShown] = useState(0);

  useEffect(() => {
    if (!inView || reduced) return;
    let frame = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / DURATION_MS);
      const eased = 1 - Math.pow(1 - t, 3);
      setShown(Math.round(value * eased));
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [inView, reduced, value]);

  const display = reduced || !inView ? value : shown;
  return (
    <span ref={ref} className={className}>
      <span aria-hidden="true">{format.format(display)}</span>
      <span className="sr-only">{format.format(value)}</span>
    </span>
  );
}
