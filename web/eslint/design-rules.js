// Local ESLint plugin that enforces the design rules in web/PLAN.md §1.4.
// Every colour comes from our tokens (bg-paper, text-ink, ...). Tailwind's default palette,
// gradients, blur and heavy shadows are rejected wherever a class string appears.

const PALETTE =
  "slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose|white|black";
const PREFIX =
  "bg|text|border|ring|fill|stroke|outline|divide|from|via|to|shadow|decoration|accent|caret|placeholder|ring-offset";

export const BANNED = [
  {
    re: new RegExp(`(?<![\\w-])(?:${PREFIX})-(?:${PALETTE})(?:-\\d{2,3})?(?![\\w-])`),
    why: "default Tailwind colour; use a design token (paper, sheet, ink, ledger, marker, redline, ...)",
  },
  {
    re: /(?<![\w-])bg-(?:linear|radial|conic|gradient)-[\w-]+/,
    why: "gradients are banned",
  },
  {
    re: /(?<![\w-])backdrop-blur(?:-[\w]+)?(?![\w-])/,
    why: "glass / blur effects are banned",
  },
  {
    re: /(?<![\w-])(?:shadow|drop-shadow)-(?:sm|md|lg|xl|2xl)(?![\w-])/,
    why: "use 1px rules instead of drop shadows",
  },
  {
    re: /(?<![\w-])bg-clip-text(?![\w-])/,
    why: "gradient text is banned",
  },
];

const noBannedClasses = {
  meta: {
    type: "problem",
    docs: { description: "Disallow styles that break the PolicyPilot design rules" },
    messages: { banned: "`{{cls}}`: {{why}} (web/PLAN.md §1.4)." },
    schema: [],
  },
  create(context) {
    const check = (node, text) => {
      for (const { re, why } of BANNED) {
        const match = text.match(re);
        if (match) context.report({ node, messageId: "banned", data: { cls: match[0], why } });
      }
    };
    return {
      Literal(node) {
        if (typeof node.value === "string") check(node, node.value);
      },
      TemplateElement(node) {
        check(node, node.value.raw);
      },
    };
  },
};

export default {
  meta: { name: "policypilot-design" },
  rules: { "no-banned-classes": noBannedClasses },
};
