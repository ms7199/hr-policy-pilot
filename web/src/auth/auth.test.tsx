import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { apiError, json, ME_EMPLOYEE, ME_HR, mockApi, TOKEN } from "@/test/mockApi";
import { renderRoute } from "@/test/render";

import { getLastEndReason, getSession, startSession } from "./session";

const user = () => userEvent.setup();

describe("session", () => {
  it("is saved for the tab and ends by itself when the token expires", () => {
    vi.useFakeTimers();
    startSession("abc", 60);

    expect(getSession()?.token).toBe("abc");
    expect(sessionStorage.getItem("pp-session")).toContain("abc");

    vi.advanceTimersByTime(60_000);

    expect(getSession()).toBeNull();
    expect(getLastEndReason()).toBe("expired");
    expect(sessionStorage.getItem("pp-session")).toBeNull();
  });
});

describe("protected pages", () => {
  it("send you to log in, then back to where you were going", async () => {
    mockApi({
      "POST /api/v1/auth/login": () => json(200, TOKEN),
      "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE),
    });
    const { router } = renderRoute("/app/profile");

    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();

    const u = user();
    await u.type(screen.getByLabelText("Work email"), "aditya.nair@zentrova.example");
    await u.type(screen.getByLabelText("Password"), "Correct-Horse-9");
    await u.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByRole("heading", { name: "Your account" })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/app/profile");
  });

  it("log you out when the server stops accepting the session", async () => {
    startSession("revoked", 3600);
    mockApi({ "GET /api/v1/auth/me": () => apiError(401, "unauthenticated", "Expired.") });
    renderRoute("/app");

    expect(await screen.findByRole("heading", { name: "Log in" })).toBeInTheDocument();
    expect(screen.getByText("Your session ended. Please log in again.")).toBeInTheDocument();
    expect(getSession()).toBeNull();
  });
});

describe("login", () => {
  it("checks the form before sending anything", async () => {
    const fetchMock = mockApi({});
    renderRoute("/login");

    await user().click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("shows the server's message and a reference when the login is refused", async () => {
    mockApi({
      "POST /api/v1/auth/login": () =>
        apiError(401, "unauthenticated", "Invalid email or password."),
    });
    renderRoute("/login");

    const u = user();
    await u.type(screen.getByLabelText("Work email"), "someone@zentrova.example");
    await u.type(screen.getByLabelText("Password"), "wrong-password");
    await u.click(screen.getByRole("button", { name: "Log in" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Invalid email or password.");
    expect(alert).toHaveTextContent("req-test-123");
    expect(getSession()).toBeNull();
  });

  it("explains rate limiting in plain words", async () => {
    mockApi({ "POST /api/v1/auth/login": () => apiError(429, "rate_limited", "Too many.") });
    renderRoute("/login");

    const u = user();
    await u.type(screen.getByLabelText("Work email"), "a@zentrova.example");
    await u.type(screen.getByLabelText("Password"), "whatever-it-is");
    await u.click(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("wait a minute");
  });
});

describe("signup", () => {
  it("catches mismatched passwords", async () => {
    const fetchMock = mockApi({});
    renderRoute("/signup");

    const u = user();
    await u.type(screen.getByLabelText("Company name"), "Acme");
    await u.type(screen.getByLabelText("Your name"), "Asha Rao");
    await u.type(screen.getByLabelText("Work email"), "asha@acme.example");
    await u.type(screen.getByLabelText("Password"), "Long-enough-1");
    await u.type(screen.getByLabelText("Repeat password"), "Long-enough-2");
    await u.click(screen.getByRole("button", { name: "Create company" }));

    expect(await screen.findByText("The passwords don't match.")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("sends a two-letter code for another country and lands in the app", async () => {
    const fetchMock = mockApi({
      "POST /api/v1/auth/signup": () => json(201, TOKEN),
      "GET /api/v1/auth/me": () => json(200, { ...ME_HR, country: "SG" }),
    });
    renderRoute("/signup");

    const u = user();
    await u.type(screen.getByLabelText("Company name"), "Acme");
    await u.type(screen.getByLabelText("Your name"), "Asha Rao");
    await u.type(screen.getByLabelText("Work email"), "asha@acme.example");
    await u.selectOptions(screen.getByLabelText("Your office country"), "OTHER");
    await u.type(screen.getByLabelText("Country code"), "sg");
    await u.type(screen.getByLabelText("Password"), "Long-enough-1");
    await u.type(screen.getByLabelText("Repeat password"), "Long-enough-1");
    await u.click(screen.getByRole("button", { name: "Create company" }));

    expect(await screen.findByRole("heading", { name: /Good to see you/ })).toBeInTheDocument();
    const signupCall = fetchMock.mock.calls.find(([r]) => r.url.endsWith("/auth/signup"));
    expect(await signupCall?.[0].json()).toMatchObject({ country: "SG", company_name: "Acme" });
  });

  it("puts 'email already used' next to the email field", async () => {
    mockApi({
      "POST /api/v1/auth/signup": () =>
        apiError(409, "conflict", "An account with this email already exists."),
    });
    renderRoute("/signup");

    const u = user();
    await u.type(screen.getByLabelText("Company name"), "Acme");
    await u.type(screen.getByLabelText("Your name"), "Asha Rao");
    await u.type(screen.getByLabelText("Work email"), "taken@acme.example");
    await u.type(screen.getByLabelText("Password"), "Long-enough-1");
    await u.type(screen.getByLabelText("Repeat password"), "Long-enough-1");
    await u.click(screen.getByRole("button", { name: "Create company" }));

    expect(await screen.findByText("An account with this email already exists.")).toBeVisible();
    expect(screen.getByLabelText("Work email")).toHaveAttribute("aria-invalid", "true");
  });
});

describe("accept invite", () => {
  it("explains an incomplete link without showing the form", () => {
    renderRoute("/accept-invite");
    expect(screen.getByText(/This link is incomplete/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Choose a password")).not.toBeInTheDocument();
  });

  it("sets the password and opens the app", async () => {
    const fetchMock = mockApi({
      "POST /api/v1/auth/accept-invite": () => json(200, TOKEN),
      "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE),
    });
    renderRoute("/accept-invite?token=abcdefghijklmnopqrstuvwxyz");

    const u = user();
    await u.type(screen.getByLabelText("Choose a password"), "Long-enough-1");
    await u.type(screen.getByLabelText("Repeat password"), "Long-enough-1");
    await u.click(screen.getByRole("button", { name: "Set password and continue" }));

    expect(await screen.findByRole("heading", { name: "Good to see you, Aditya." })).toBeVisible();
    const body: unknown = await fetchMock.mock.calls[0]?.[0].json();
    expect(body).toEqual({ token: "abcdefghijklmnopqrstuvwxyz", password: "Long-enough-1" });
  });

  it("shows the server's message for a used or expired link", async () => {
    mockApi({
      "POST /api/v1/auth/accept-invite": () =>
        apiError(400, "invalid_invite", "This invite link is invalid, already used or expired."),
    });
    renderRoute("/accept-invite?token=abcdefghijklmnopqrstuvwxyz");

    const u = user();
    await u.type(screen.getByLabelText("Choose a password"), "Long-enough-1");
    await u.type(screen.getByLabelText("Repeat password"), "Long-enough-1");
    await u.click(screen.getByRole("button", { name: "Set password and continue" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("already used or expired");
    expect(screen.queryByLabelText("Choose a password")).not.toBeInTheDocument();
  });
});

describe("demo login", () => {
  it("opens the app as the demo employee from the home page", async () => {
    const fetchMock = mockApi({
      "POST /api/v1/auth/demo-login": () => json(200, TOKEN),
      "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE),
    });
    renderRoute("/");

    await user().click(screen.getByRole("button", { name: /Try as an employee/ }));

    expect(await screen.findByRole("heading", { name: "Good to see you, Aditya." })).toBeVisible();
    expect(screen.getByText(/You're in the demo company/)).toBeInTheDocument();
    expect(getSession()?.demo).toBe(true);
    expect(await fetchMock.mock.calls[0]?.[0].json()).toEqual({ role: "employee" });
  });

  it("says so when the demo isn't set up", async () => {
    mockApi({
      "POST /api/v1/auth/demo-login": () =>
        apiError(404, "not_found", "The demo accounts are not set up yet."),
    });
    renderRoute("/login");

    await user().click(screen.getByRole("button", { name: /Try as HR/ }));

    expect(await screen.findByRole("alert")).toHaveTextContent("not set up yet");
  });
});

describe("app", () => {
  it("shows HR-only menu items to HR admins", async () => {
    startSession("t", 3600);
    mockApi({ "GET /api/v1/auth/me": () => json(200, ME_HR) });
    renderRoute("/app");

    const nav = await screen.findByRole("navigation", { name: "App" });
    expect(within(nav).getByText("Policy documents")).toBeInTheDocument();
    expect(within(nav).getByText("Employees")).toBeInTheDocument();
  });

  it("hides HR-only menu items from employees", async () => {
    startSession("t", 3600);
    mockApi({ "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE) });
    renderRoute("/app");

    const nav = await screen.findByRole("navigation", { name: "App" });
    expect(within(nav).queryByText("Policy documents")).not.toBeInTheDocument();
    expect(within(nav).getByText("Ask a question")).toBeInTheDocument();
  });

  it("keeps you logged in when the current password is wrong", async () => {
    startSession("t", 3600);
    mockApi({
      "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE),
      "POST /api/v1/auth/change-password": () =>
        apiError(401, "unauthenticated", "Current password is incorrect."),
    });
    renderRoute("/app/profile");

    const u = user();
    await u.type(await screen.findByLabelText("Current password"), "not-my-password");
    await u.type(screen.getByLabelText("New password"), "Brand-new-pass-1");
    await u.type(screen.getByLabelText("Repeat new password"), "Brand-new-pass-1");
    await u.click(screen.getByRole("button", { name: "Change password" }));

    expect(await screen.findByText("Current password is incorrect.")).toBeVisible();
    expect(getSession()).not.toBeNull();
  });

  it("turns off password changes for demo accounts", async () => {
    startSession("t", 3600, true);
    mockApi({ "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE) });
    renderRoute("/app/profile");

    expect(await screen.findByText(/turned off for demo accounts/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Current password")).not.toBeInTheDocument();
  });

  it("logs out back to the home page", async () => {
    startSession("t", 3600);
    mockApi({ "GET /api/v1/auth/me": () => json(200, ME_EMPLOYEE) });
    const { router } = renderRoute("/app");

    await user().click(await screen.findByRole("button", { name: "Log out" }));

    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/");
    });
    expect(getSession()).toBeNull();
  });
});
