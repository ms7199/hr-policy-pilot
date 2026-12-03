import type { ReactNode } from "react";

import { ApiError } from "@/api/errors";

/**
 * A form-level message: the server's error (with its request ID, so support can find it
 * in the logs) or a plain notice.
 */
export function FormAlert({
  error,
  tone = "error",
  children,
}: {
  error?: unknown;
  tone?: "error" | "info";
  children?: ReactNode;
}) {
  const message =
    children ??
    (error instanceof ApiError
      ? error.message
      : error
        ? "Something went wrong. Please try again."
        : null);
  if (!message) return null;
  const requestId = error instanceof ApiError ? error.requestId : null;
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={
        tone === "error"
          ? "border-l-2 border-redline py-1 pl-4 text-[14.5px]"
          : "border-l-2 border-ledger py-1 pl-4 text-[14.5px]"
      }
    >
      <p>{message}</p>
      {requestId && (
        <p className="mt-1 font-mono text-[11px] text-ink-muted">Reference: {requestId}</p>
      )}
    </div>
  );
}
