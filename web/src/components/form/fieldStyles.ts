import { cn } from "@/lib/cn";

/** Text input / select look: paper field, 1px rule, ink focus ring, rust when invalid. */
export function inputClasses(invalid = false): string {
  return cn(
    "block h-11 w-full rounded-sm border bg-sheet px-3 text-[15px] text-ink placeholder:text-ink-muted",
    "transition-colors duration-150 focus:outline-2 focus:outline-offset-1 focus:outline-ledger",
    "disabled:cursor-not-allowed disabled:opacity-60",
    invalid ? "border-redline" : "border-rule-strong hover:border-ink-muted",
  );
}
