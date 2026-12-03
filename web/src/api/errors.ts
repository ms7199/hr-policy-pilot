/**
 * One error type for every failed API call, built from the backend's error body
 * `{ code, message, request_id, details }`. The request ID is shown to users so a
 * problem can be traced in the server logs.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;
  /** Field name → message, from a 422 validation error. */
  readonly fieldErrors: Readonly<Record<string, string>>;

  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
    fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.fieldErrors = fieldErrors;
  }

  static network(): ApiError {
    return new ApiError(
      0,
      "network",
      "We couldn't reach PolicyPilot. Check your connection and try again.",
    );
  }

  static fromResponse(response: Response, body: unknown): ApiError {
    const parsed = isRecord(body) ? body : {};
    const code = typeof parsed.code === "string" ? parsed.code : `http_${response.status}`;
    const requestId =
      typeof parsed.request_id === "string"
        ? parsed.request_id
        : response.headers.get("X-Request-ID");
    const message =
      response.status === 429
        ? "Too many attempts. Please wait a minute and try again."
        : typeof parsed.message === "string"
          ? parsed.message
          : "Something went wrong. Please try again.";
    return new ApiError(response.status, code, message, requestId, fieldErrorsFrom(parsed.details));
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** FastAPI validation details: [{ loc: ["body", "email"], msg: "..." }, ...]. */
function fieldErrorsFrom(details: unknown): Record<string, string> {
  if (!Array.isArray(details)) return {};
  const out: Record<string, string> = {};
  for (const item of details) {
    if (!isRecord(item) || !Array.isArray(item.loc) || typeof item.msg !== "string") continue;
    const loc: unknown[] = item.loc;
    const field = loc.at(-1);
    if (typeof field === "string" && !(field in out)) out[field] = item.msg;
  }
  return out;
}
