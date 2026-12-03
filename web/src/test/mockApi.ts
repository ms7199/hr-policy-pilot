import { vi } from "vitest";

type Handler = (request: Request) => Response | Promise<Response>;

export function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

export function apiError(status: number, code: string, message: string): Response {
  return json(status, { code, message, request_id: "req-test-123" });
}

/**
 * Replace fetch with handlers keyed by "METHOD /path". Unknown calls fail loudly with a
 * 404 so a test never silently hits the network. Returns the mock to inspect calls.
 */
export function mockApi(handlers: Record<string, Handler>) {
  const fetchMock = vi.fn(async (request: Request) => {
    const key = `${request.method} ${new URL(request.url).pathname}`;
    const handler = handlers[key];
    if (!handler) return apiError(404, "not_found", `No mock for ${key}`);
    return handler(request);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

export const TOKEN = { access_token: "test-token", token_type: "bearer", expires_in: 3600 };

export const ME_EMPLOYEE = {
  id: "11111111-1111-1111-1111-111111111111",
  email: "aditya.nair@zentrova.example",
  full_name: "Aditya Nair",
  role: "employee",
  country: "IN",
  office: "Bengaluru",
  department: "Engineering",
  designation: "Software Engineer",
  company: {
    id: "22222222-2222-2222-2222-222222222222",
    name: "Zentrova Technologies",
    slug: "zentrova",
  },
};

export const ME_HR = {
  ...ME_EMPLOYEE,
  id: "33333333-3333-3333-3333-333333333333",
  email: "hr.admin@zentrova.example",
  full_name: "Meera Krishnan",
  role: "hr_admin",
  department: "People Operations",
  designation: "HR Admin",
};
