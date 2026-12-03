import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

/**
 * Highlighter stroke over cited text. When `lit` turns on, the stroke is drawn left to
 * right, like a marker pen; it wraps cleanly across lines.
 */
export function Marker({
  lit = true,
  children,
  className,
}: {
  lit?: boolean;
  children: ReactNode;
  className?: string;
}) {
  return (
    <mark
      data-lit={lit}
      className={cn(
        "box-decoration-clone bg-[linear-gradient(var(--marker),var(--marker))] bg-no-repeat px-0.5 text-inherit",
        "transition-[background-size] duration-500 ease-out",
        lit ? "bg-[length:100%_100%]" : "bg-[length:0%_100%]",
        className,
      )}
    >
      {children}
    </mark>
  );
}
