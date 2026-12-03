import type { FieldValues, Path, UseFormSetError } from "react-hook-form";

import { ApiError } from "@/api/errors";

/**
 * Put the server's per-field validation messages (422) next to the matching inputs.
 * Returns true when at least one field message was shown.
 */
export function applyServerErrors<T extends FieldValues>(
  error: unknown,
  setError: UseFormSetError<T>,
  fields: readonly Path<T>[],
): boolean {
  if (!(error instanceof ApiError)) return false;
  let shown = false;
  for (const field of fields) {
    const message = error.fieldErrors[field];
    if (message) {
      setError(field, { type: "server", message });
      shown = true;
    }
  }
  return shown;
}
