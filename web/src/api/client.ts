import createClient from "openapi-fetch";

import { endSession, getSession } from "@/auth/session";
import { env } from "@/env";

import { ApiError } from "./errors";
import type { paths } from "./schema";

/**
 * Typed API client. Paths, params and bodies come from the generated OpenAPI types
 * (`make web-types`), so a backend change that breaks the frontend fails `tsc`.
 */
export const api = createClient<paths>({
  baseUrl: env.VITE_API_BASE_URL,
  // Resolve fetch per call (not once at import) so tests can stub it.
  fetch: (request) => globalThis.fetch(request),
});

// A wrong current password is reported as 401 too; that must not end the session.
const KEEP_SESSION_ON_401 = ["/api/v1/auth/change-password"];

api.use({
  onRequest({ request }) {
    const session = getSession();
    if (session) request.headers.set("Authorization", `Bearer ${session.token}`);
    return request;
  },
  onResponse({ request, response }) {
    const path = new URL(request.url).pathname;
    if (response.status === 401 && getSession() && !KEEP_SESSION_ON_401.includes(path)) {
      // Token expired or the account was disabled: back to the login page.
      endSession("expired");
    }
    return response;
  },
});

interface FetchResult<T> {
  data?: T;
  error?: unknown;
  response: Response;
}

/** Await an API call and return its data, or throw an ApiError. */
export async function call<T>(request: Promise<FetchResult<T>>): Promise<T> {
  const result = await send(request);
  if (result.data === undefined) {
    throw new ApiError(result.response.status, "empty_response", "The server sent no data.");
  }
  return result.data;
}

/** Same as `call`, for endpoints that answer 204 No Content. */
export async function callVoid(request: Promise<FetchResult<unknown>>): Promise<void> {
  await send(request);
}

async function send<T>(request: Promise<FetchResult<T>>): Promise<FetchResult<T>> {
  let result: FetchResult<T>;
  try {
    result = await request;
  } catch {
    throw ApiError.network();
  }
  if (!result.response.ok || result.error !== undefined) {
    throw ApiError.fromResponse(result.response, result.error);
  }
  return result;
}
