import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderRoute } from "@/test/render";

describe("routes", () => {
  it("renders the home page", () => {
    renderRoute("/");
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("page number");
  });

  it("shows the not-found page for unknown paths, with a way back", () => {
    renderRoute("/no/such/page");
    expect(screen.getByRole("heading", { name: /isn't in the handbook/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to the start" })).toHaveAttribute("href", "/");
  });
});
