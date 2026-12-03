import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { startSession } from "@/auth/session";
import { apiError, json, ME_EMPLOYEE, ME_HR, mockApi } from "@/test/mockApi";
import { renderRoute } from "@/test/render";

const user = () => userEvent.setup();

function employee(overrides: Record<string, unknown> = {}) {
  return {
    id: "44444444-4444-4444-4444-444444444444",
    emp_code: "ZT0042",
    email: "priya.sharma@zentrova.example",
    full_name: "Priya Sharma",
    role: "employee",
    status: "active",
    country: "IN",
    office: "Bengaluru",
    department: "Finance",
    designation: "Analyst",
    grade: "L3",
    manager_id: null,
    date_of_joining: "2024-04-01",
    employment_type: "Full-time",
    employment_status: "Confirmed",
    work_arrangement: "Hybrid",
    last_login_at: null,
    created_at: "2026-11-17T10:00:00Z",
    ...overrides,
  };
}

const page = (items: unknown[], total = items.length, offset = 0) =>
  json(200, { items, total, limit: 50, offset });

function asHr() {
  startSession("t", 3600);
}

describe("employees list", () => {
  it("lists employees with their status and a link to each", async () => {
    asHr();
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "GET /api/v1/employees": () =>
        page([employee(), employee({ id: "5", full_name: "Tom Hale", status: "invited" })], 424),
    });
    renderRoute("/app/employees");

    const table = await screen.findByRole("table", { name: "Employees" });
    expect(within(table).getByRole("link", { name: "Priya Sharma" })).toHaveAttribute(
      "href",
      "/app/employees/44444444-4444-4444-4444-444444444444",
    );
    expect(within(table).getByText("Invited")).toBeInTheDocument();
    expect(screen.getByText("424 in total")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Pages" })).toHaveTextContent("1–2 of 424");
  });

  it("sends filters and search to the API", async () => {
    asHr();
    const fetchMock = mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "GET /api/v1/employees": () => page([employee()]),
    });
    renderRoute("/app/employees");
    await screen.findByRole("table", { name: "Employees" });

    const u = user();
    await u.selectOptions(screen.getByLabelText("Country"), "AE");
    await u.type(screen.getByLabelText(/Search by name/), "priya");

    await waitFor(() => {
      const urls = fetchMock.mock.calls.map(([r]) => new URL(r.url));
      const last = urls.filter((url) => url.pathname === "/api/v1/employees").at(-1);
      expect(last?.searchParams.get("country")).toBe("AE");
      expect(last?.searchParams.get("q")).toBe("priya");
    });
  });

  it("offers to clear filters when nothing matches", async () => {
    asHr();
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "GET /api/v1/employees": () => page([]),
    });
    renderRoute("/app/employees?status=disabled");

    expect(await screen.findByText("No one matches these filters.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Clear filters" })).toBeInTheDocument();
  });

  it("is not shown to employees", async () => {
    startSession("t", 3600);
    const fetchMock = mockApi({ "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE) });
    renderRoute("/app/employees");

    expect(await screen.findByText("This part is for your HR team.")).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([r]) => r.url.includes("/api/v1/employees"))).toBe(false);
  });
});

describe("invite", () => {
  it("invites someone and shows the link to send them", async () => {
    asHr();
    const fetchMock = mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "POST /api/v1/employees/invite": () =>
        json(201, {
          employee: employee({ status: "invited", country: "GB" }),
          invite: {
            invite_url: "http://localhost:5173/accept-invite?token=abcdefghijklmnopqrstuvwxyz",
            expires_at: "2026-11-27T10:00:00Z",
          },
        }),
    });
    renderRoute("/app/employees/invite");

    const u = user();
    await u.type(await screen.findByLabelText("Full name"), "Priya Sharma");
    await u.type(screen.getByLabelText("Work email"), "priya.sharma@zentrova.example");
    await u.selectOptions(screen.getByLabelText("Office country"), "GB");
    await u.click(screen.getByRole("button", { name: "Invite and get link" }));

    expect(await screen.findByRole("heading", { name: "Priya Sharma is invited." })).toBeVisible();
    expect(screen.getByLabelText("Invite link")).toHaveValue(
      "http://localhost:5173/accept-invite?token=abcdefghijklmnopqrstuvwxyz",
    );
    const call = fetchMock.mock.calls.find(([r]) => r.url.endsWith("/employees/invite"));
    const body: unknown = await call?.[0].json();
    // Empty optional fields are left out, not sent as "".
    expect(body).toEqual({
      full_name: "Priya Sharma",
      email: "priya.sharma@zentrova.example",
      country: "GB",
      role: "employee",
    });

    await u.click(screen.getByRole("button", { name: "Copy" }));
    expect(await navigator.clipboard.readText()).toContain("accept-invite?token=");
  });

  it("puts 'already exists' next to the email", async () => {
    asHr();
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "POST /api/v1/employees/invite": () =>
        apiError(409, "conflict", "An account with this email already exists."),
    });
    renderRoute("/app/employees/invite");

    const u = user();
    await u.type(await screen.findByLabelText("Full name"), "Priya Sharma");
    await u.type(screen.getByLabelText("Work email"), "taken@zentrova.example");
    await u.click(screen.getByRole("button", { name: "Invite and get link" }));

    expect(await screen.findByText("An account with this email already exists.")).toBeVisible();
    expect(screen.getByLabelText("Work email")).toHaveAttribute("aria-invalid", "true");
  });
});

describe("import", () => {
  it("rejects a non-CSV file before uploading", async () => {
    asHr();
    const fetchMock = mockApi({ "GET /api/v1/auth/me": () => json(200, ME_HR) });
    renderRoute("/app/employees/import");

    const u = userEvent.setup({ applyAccept: false });
    await u.upload(
      await screen.findByLabelText("CSV file"),
      new File(["x"], "people.xlsx", { type: "application/vnd.ms-excel" }),
    );
    await u.click(screen.getByRole("button", { name: "Import" }));

    expect(screen.getByText("The file must be a .csv file.")).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([r]) => r.url.includes("/import"))).toBe(false);
  });

  it("uploads the file and reports what happened", async () => {
    asHr();
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "POST /api/v1/employees/import": (request) => {
        // jsdom's FormData can't be read back through Node's Request, so check the shape:
        // a multipart upload must not be labelled as JSON (the browser sets the boundary).
        expect(request.headers.get("content-type") ?? "").not.toContain("application/json");
        return json(200, {
          created: 2,
          skipped_existing: 418,
          errors: [{ row: 7, emp_code: "ZT0099", error: "Unknown country: Narnia." }],
          invites: [
            { emp_code: "ZT0421", email: "a@zentrova.example", invite_url: "http://x/1" },
            { emp_code: "ZT0422", email: "b@zentrova.example", invite_url: "http://x/2" },
          ],
          invites_expire_at: "2026-11-27T10:00:00Z",
        });
      },
    });
    renderRoute("/app/employees/import");

    const u = user();
    await u.upload(
      await screen.findByLabelText("CSV file"),
      new File(["employee_id,full_name,work_email,country\n"], "employees.csv", {
        type: "text/csv",
      }),
    );
    await u.click(screen.getByRole("button", { name: "Import" }));

    expect(await screen.findByText("Already there")).toBeInTheDocument();
    expect(screen.getByText("418")).toBeInTheDocument();
    expect(screen.getByText("Unknown country: Narnia.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Download invite links (CSV)" })).toBeVisible();
  });
});

describe("employee detail", () => {
  it("asks before disabling an account, then disables it", async () => {
    asHr();
    const fetchMock = mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "GET /api/v1/employees/44444444-4444-4444-4444-444444444444": () => json(200, employee()),
      "PATCH /api/v1/employees/44444444-4444-4444-4444-444444444444": () =>
        json(200, employee({ status: "disabled" })),
      "GET /api/v1/employees": () => page([]),
    });
    renderRoute("/app/employees/44444444-4444-4444-4444-444444444444");

    const u = user();
    await u.click(await screen.findByRole("button", { name: "Disable account" }));
    expect(screen.getByText("Disable Priya Sharma's account?")).toBeVisible();
    await u.click(screen.getByRole("button", { name: "Yes, disable" }));

    expect(await screen.findByRole("button", { name: "Re-enable account" })).toBeVisible();
    const patch = fetchMock.mock.calls.find(([r]) => r.method === "PATCH");
    expect(await patch?.[0].json()).toEqual({ status: "disabled" });
  });

  it("changes someone's access", async () => {
    asHr();
    const fetchMock = mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "GET /api/v1/employees/44444444-4444-4444-4444-444444444444": () => json(200, employee()),
      "PATCH /api/v1/employees/44444444-4444-4444-4444-444444444444": () =>
        json(200, employee({ role: "hr_admin" })),
    });
    renderRoute("/app/employees/44444444-4444-4444-4444-444444444444");

    const u = user();
    const save = await screen.findByRole("button", { name: "Save access" });
    expect(save).toBeDisabled();
    await u.click(screen.getByRole("radio", { name: "HR admin" }));
    await u.click(save);

    await waitFor(() => {
      expect(fetchMock.mock.calls.some(([r]) => r.method === "PATCH")).toBe(true);
    });
    const patch = fetchMock.mock.calls.find(([r]) => r.method === "PATCH");
    expect(await patch?.[0].json()).toEqual({ role: "hr_admin" });
  });

  it("offers a new invite link for people who haven't joined yet", async () => {
    asHr();
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "GET /api/v1/employees/44444444-4444-4444-4444-444444444444": () =>
        json(200, employee({ status: "invited" })),
      "POST /api/v1/employees/44444444-4444-4444-4444-444444444444/invite": () =>
        json(201, { invite_url: "http://x/new-link", expires_at: "2026-11-27T10:00:00Z" }),
    });
    renderRoute("/app/employees/44444444-4444-4444-4444-444444444444");

    await user().click(await screen.findByRole("button", { name: "Create a new invite link" }));

    expect(await screen.findByLabelText("New invite link")).toHaveValue("http://x/new-link");
    expect(screen.queryByRole("button", { name: "Disable account" })).not.toBeInTheDocument();
  });

  it("doesn't let you remove your own access", async () => {
    asHr();
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      [`GET /api/v1/employees/${ME_HR.id}`]: () =>
        json(200, employee({ id: ME_HR.id, full_name: ME_HR.full_name, role: "hr_admin" })),
    });
    renderRoute(`/app/employees/${ME_HR.id}`);

    expect(await screen.findByText(/This is you/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Disable account" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save access" })).not.toBeInTheDocument();
  });

  it("explains an unknown employee", async () => {
    asHr();
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_HR),
      "GET /api/v1/employees/nope": () => apiError(404, "not_found", "Employee not found."),
    });
    renderRoute("/app/employees/nope");

    expect(
      await screen.findByText("We couldn't find this employee in your company."),
    ).toBeVisible();
  });
});
