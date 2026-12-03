import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { renderRoute } from "@/test/render";

import { REGISTER } from "./content";

function renderHome() {
  return renderRoute("/");
}

describe("HomePage", () => {
  it("has one h1 and every numbered section", () => {
    renderHome();
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    for (const name of [
      /hard to find/,
      /Three steps/,
      /Pick a question/,
      /An answer you can check/,
      /right answer for each office/,
      /fewer repeat questions/,
      /What it won't do/,
      /Every policy in one place/,
    ]) {
      expect(screen.getByRole("heading", { level: 2, name })).toBeInTheDocument();
    }
  });

  it("keeps engineering details off the page", () => {
    renderHome();
    const text = document.body.textContent;
    for (const term of ["pgvector", "embedding", "rerank", "row-level", "Docker", "step 5"]) {
      expect(text).not.toContain(term);
    }
  });

  it("shows every policy in the register, with the old version marked retired", () => {
    renderHome();
    const table = screen.getByRole("table");
    expect(within(table).getAllByRole("row")).toHaveLength(REGISTER.length + 1);
    expect(within(table).getByText("Retired")).toBeInTheDocument();
  });
});

describe("Countries", () => {
  it("gives each office its own rule, and says when the policies don't cover it", async () => {
    renderHome();
    const user = userEvent.setup();
    const panel = () => screen.getByRole("tabpanel");

    expect(within(panel()).getByText(/extended once, by up to 3 months/)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /UAE/ }));
    expect(within(panel()).getByText(/cannot be extended/)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Singapore/ }));
    expect(within(panel()).getByText("Not covered")).toBeInTheDocument();
    expect(within(panel()).getByText(/Ask HR/)).toBeInTheDocument();
  });

  it("moves between countries with the arrow keys", async () => {
    renderHome();
    const user = userEvent.setup();

    await user.click(screen.getByRole("tab", { name: /India/ }));
    await user.keyboard("{ArrowRight}");

    expect(screen.getByRole("tab", { name: /United Kingdom/ })).toHaveAttribute(
      "aria-selected",
      "true",
    );
    expect(screen.getByRole("tab", { name: /United Kingdom/ })).toHaveFocus();
  });
});

describe("Example answer", () => {
  it("highlights the cited lines when a footnote is chosen", async () => {
    renderHome();
    const user = userEvent.setup();

    const example = document.getElementById("example");
    if (!example) throw new Error("example section missing");
    const section = within(example);

    await user.click(section.getByRole("button", { name: /Footnote 2/ }));

    expect(section.getByRole("button", { name: /Footnote 2/ })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    const encashment = section.getByText(/Encashment: earned leave is encashed only at separation/);
    expect(encashment.closest("mark")).toHaveAttribute("data-lit", "true");
    const carry = section.getByText(/Carry forward: unused earned leave/);
    expect(carry.closest("mark")).toHaveAttribute("data-lit", "false");
  });
});

describe("Try it", () => {
  it("shows the answer and source for the chosen question", async () => {
    renderHome();
    const user = userEvent.setup();
    const answer = () => screen.getByRole("article", { name: "Answer" });

    await user.click(screen.getByRole("button", { name: /Can I fly business class/ }));
    expect(within(answer()).getByText(/Business class is only for L8/)).toBeInTheDocument();
    expect(within(answer()).getByText(/Travel and Expense Policy · v4.1/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Can I fly business class/ })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("answers 'not covered' instead of borrowing another country's rule", async () => {
    renderHome();
    const user = userEvent.setup();

    await user.click(screen.getByRole("button", { name: /Singapore office/ }));

    const answer = screen.getByRole("article", { name: "Answer" });
    expect(within(answer).getByText("Not covered")).toBeInTheDocument();
    expect(within(answer).queryByText(/90 days/)).not.toBeInTheDocument();
  });
});

describe("Product preview", () => {
  it("can be paused", async () => {
    renderHome();
    const user = userEvent.setup();

    await user.click(screen.getByRole("button", { name: "Pause preview" }));
    expect(screen.getByRole("button", { name: "Play preview" })).toBeInTheDocument();
  });
});
