import { describe, expect, it } from "vitest";

import { BANNED } from "../../eslint/design-rules.js";

const isBanned = (cls: string) => BANNED.some(({ re }) => re.test(cls));

describe("design rules (web/PLAN.md §1.4)", () => {
  it.each([
    "bg-slate-500",
    "text-teal-700",
    "hover:bg-indigo-600",
    "text-white",
    "from-purple-500",
    "bg-linear-to-r",
    "bg-gradient-to-r",
    "backdrop-blur-md",
    "shadow-lg",
    "bg-clip-text",
  ])("rejects %s", (cls) => {
    expect(isBanned(cls)).toBe(true);
  });

  it.each([
    "bg-paper",
    "text-ink-muted",
    "border-rule-strong",
    "hover:bg-ledger-hover",
    "text-redline",
    "bg-[linear-gradient(var(--marker),var(--marker))]",
    "text-sm",
    "to-do-list",
  ])("allows %s", (cls) => {
    expect(isBanned(cls)).toBe(false);
  });
});
