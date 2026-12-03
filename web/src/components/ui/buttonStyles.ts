import { cn } from "@/lib/cn";

export type ButtonVariant = "primary" | "quiet" | "danger";
export type ButtonSize = "md" | "sm";

const VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-ledger text-on-ledger hover:bg-ledger-hover",
  quiet: "border-rule-strong text-ink hover:border-ink",
  danger: "border-danger text-danger hover:bg-danger hover:text-sheet",
};

const SIZES: Record<ButtonSize, string> = {
  md: "h-11 px-[18px] text-[15px]",
  sm: "h-[34px] px-3 text-sm",
};

/** Button classes, shared by <Button> and links styled as buttons. */
export function buttonClasses(variant: ButtonVariant = "primary", size: ButtonSize = "md"): string {
  return cn(
    "group inline-flex items-center gap-2.5 rounded-sm border border-transparent font-medium leading-none",
    "transition-colors duration-150 ease-out disabled:cursor-not-allowed disabled:opacity-50",
    VARIANTS[variant],
    SIZES[size],
  );
}
