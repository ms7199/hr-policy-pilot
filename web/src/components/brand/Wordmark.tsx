import { cn } from "@/lib/cn";

/** The product name set in the serif, with a § mark. No logo icon, no gradient. */
export function Wordmark({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-baseline gap-1.5 font-serif text-[22px] font-semibold leading-none tracking-[-0.01em]",
        className,
      )}
    >
      <span
        aria-hidden="true"
        className="-translate-y-px font-mono text-lg font-medium text-ledger"
      >
        §
      </span>
      PolicyPilot
    </span>
  );
}
