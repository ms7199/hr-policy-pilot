import { cn } from "@/lib/cn";

import { STATUS_LABEL } from "./api";
import type { EmployeeStatus } from "./api";

const TONE: Record<EmployeeStatus, string> = {
  active: "text-ok",
  invited: "text-ledger",
  disabled: "text-redline",
};

export function StatusPill({ status }: { status: EmployeeStatus }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 text-[13.5px] whitespace-nowrap",
        TONE[status],
      )}
    >
      <span
        aria-hidden="true"
        className={cn(
          "size-1.5 rounded-full",
          status === "invited" ? "border border-current" : "bg-current",
        )}
      />
      {STATUS_LABEL[status]}
    </span>
  );
}
