import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

/** Page width and side gutters shared by every section. */
export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("mx-auto w-full max-w-[1180px] px-4 sm:px-8 lg:px-12", className)}>
      {children}
    </div>
  );
}
