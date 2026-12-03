import { describe, expect, it } from "vitest";

import { parseEnv } from "./env";

describe("parseEnv", () => {
  it("accepts a valid API URL", () => {
    expect(parseEnv({ VITE_API_BASE_URL: "http://localhost:8000" })).toEqual({
      VITE_API_BASE_URL: "http://localhost:8000",
      VITE_DEMO_LOGIN: false,
    });
  });

  it("turns the demo buttons on only for the exact string true", () => {
    const base = { VITE_API_BASE_URL: "http://localhost:8000" };
    expect(parseEnv({ ...base, VITE_DEMO_LOGIN: "true" }).VITE_DEMO_LOGIN).toBe(true);
    expect(parseEnv({ ...base, VITE_DEMO_LOGIN: "false" }).VITE_DEMO_LOGIN).toBe(false);
    expect(() => parseEnv({ ...base, VITE_DEMO_LOGIN: "yes" })).toThrow(/VITE_DEMO_LOGIN/);
  });

  it("fails fast with a readable message when the API URL is missing or invalid", () => {
    expect(() => parseEnv({})).toThrow(/VITE_API_BASE_URL/);
    expect(() => parseEnv({ VITE_API_BASE_URL: "not a url" })).toThrow(/VITE_API_BASE_URL/);
  });
});
