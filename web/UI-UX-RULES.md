# PolicyPilot UI/UX rules

The rules every screen in `web/` follows. Read this before building or changing anything in the frontend. If something here conflicts with a screen, the screen is wrong.

Design background: `web/PLAN.md` §1. This file is the working rulebook.

---

## 1. The idea

PolicyPilot is about **trusted documents**, so the UI looks like a well-printed company handbook that someone has annotated. It must not look like a chatbot, a SaaS template or "AI".

Three signature marks carry the whole product. Use them for their meaning only:

| Mark                                | Meaning                                            | Component                             |
| ----------------------------------- | -------------------------------------------------- | ------------------------------------- |
| **Marker yellow highlight**         | "This is the exact text the answer comes from"     | `Marker`                              |
| **Footnote number** ¹ in mono green | "Here is the source"                               | footnote `<sup>`/button + source line |
| **Rust red-line note**              | "Careful": not covered, retired version, a warning | `RedlineNote`, `FormAlert`            |

Don't use yellow for decoration or red-line for anything that isn't a caution.

---

## 2. Never do this

The build rejects some of these; review rejects the rest.

- Gradients, glassmorphism, blur, glows, neon. No purple, indigo or violet.
- ✨ sparkles, robot or magic-wand icons, "AI-powered" badges, emoji, gradient text.
- Chat bubbles with avatars, or the three-dot "typing…" indicator.
- Centered hero with a product screenshot, three feature cards with icons in circles, bento grids, rows of tech logos.
- Default Tailwind colours (`bg-slate-*`, `text-teal-*`, `text-white`…) or the stock shadcn look.
- Drop shadows (`shadow-md/lg/xl`). Use a 1px rule instead.
- Split-screen login pages with illustrations.
- "Corporate Memphis" people, blob or 3D characters, AI-generated or stock illustrations. The only characters are the ink line drawings in the home page story.
- Marketing words: unlock, supercharge, seamless, empower, revolutionize, effortless, magic.
- Technical words on public or business pages: embedding, vector, rerank, RAG, LLM, pgvector, Docker, "step 5". A test fails if the home page contains them.

---

## 3. Colour

Only these tokens exist (`src/styles/tokens.css`). Tailwind's own palette is switched off, so `bg-paper`, `text-ink` and so on are the only colour classes.

| Token                     | Use for                                                                   | Never for                                         |
| ------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------- |
| `paper`                   | Page background                                                           | Cards on top of paper (use `sheet`)               |
| `sheet`                   | Cards, tables, panels, inputs, the answer page                            | Page background                                   |
| `rule` / `rule-strong`    | 1px dividers / borders of sheets and inputs                               | Text                                              |
| `ink`                     | Main text, headings, strong borders (`border-ink` for a section top rule) | Large filled areas                                |
| `ink-muted`               | Secondary text, labels, metadata                                          | Body text people must read                        |
| `ledger` / `ledger-hover` | The one primary action, links, focus ring, footnote numbers               | Decoration, more than one primary button per area |
| `on-ledger`               | Text on a `ledger` button                                                 | Anything else                                     |
| `marker`                  | Cited text, current footnote, text selection                              | Backgrounds, buttons, decoration                  |
| `redline`                 | "Not covered", retired/superseded, warnings, form errors                  | Destructive buttons (use `danger`)                |
| `danger`                  | Destructive actions: delete, disable                                      | Errors that aren't destructive                    |
| `ok`                      | Success: active, done, in force                                           | Buttons                                           |

Rules:

- Every colour works in light **and** dark. Toggle the theme on `/styleguide` and on your screen before you finish.
- Status is never shown by colour alone. Always add a word ("Active", "Retired") and, where useful, a dot.
- Text contrast must pass WCAG AA in both themes.

---

## 4. Type

Three typefaces, each with one job.

| Face               | Class                 | Job                                                                                                                                     |
| ------------------ | --------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Newsreader (serif) | `font-serif`          | Page titles, section titles, questions, answers, people's and documents' names in tables, the wordmark                                  |
| Instrument Sans    | `font-sans` (default) | Interface text: buttons, labels, forms, body copy, menus                                                                                |
| IBM Plex Mono      | `font-mono`           | Reference marks and metadata: `ZT-HR-002`, `v3.0`, `§5.1`, `p. 4`, employee codes, dates in tables, request IDs, small uppercase labels |

Scale in use:

| Element                      | Classes                                                                           |
| ---------------------------- | --------------------------------------------------------------------------------- |
| Page title (app)             | `font-serif text-[2.4rem]–[2.6rem] font-medium leading-[1.05] tracking-[-0.02em]` |
| Home headline                | `font-serif text-[clamp(2.6rem,6.4vw,5.25rem)]`                                   |
| Section title                | `font-serif text-[clamp(1.9rem,3.4vw,2.75rem)]` via `Part`                        |
| Small heading                | `font-serif text-lg`–`text-xl font-medium`                                        |
| Kicker / label above a title | `font-mono text-[12px] uppercase tracking-[0.08em] text-ink-muted`                |
| Body                         | `text-[15px]`–`text-base`, `text-ink` or `text-ink-muted`                         |
| Answer text                  | `font-serif text-[1.15rem]–[1.2rem] leading-[1.6]`, max `68ch`                    |
| Table header                 | `font-mono text-[11px] uppercase tracking-[0.06em] text-ink-muted`                |

Rules:

- One `h1` per page. Headings go in order (`h1` → `h2` → `h3`); never skip a level for size, change the classes instead.
- Reading text stays under about 68 characters per line (`max-w-[68ch]` or less).
- Sentence case everywhere ("Invite employee", not "Invite Employee").

---

## 5. Shape, space and layout

- **Corners:** `rounded-xs` (2px), `rounded-sm` (3px), `rounded-md` (4px). `rounded-full` only for dots and small tags.
- **Borders over shadows:** sheets use `border border-rule-strong bg-sheet`. Lists and sections start with a `border-t border-ink` rule and separate rows with `border-b border-rule`.
- **Width:** wrap pages in `Container` (max 1180px, side gutters 16px on phones). Forms stay narrow: `max-w-[420px]`–`[640px]`.
- **Left-aligned, editorial grid.** Two-column layouts use ratios like `md:grid-cols-[3fr_8fr]` (label column + content) or `lg:grid-cols-[7fr_5fr]`. Don't centre content blocks.
- **Space:** sections `py-16 md:py-24` on public pages, `py-12 md:py-16` in the app; form fields `gap-5`; related items `gap-3`.
- **Phones first:** every screen works at 360px wide with no sideways page scroll. Wide tables scroll inside their own box (`overflow-x-auto` + `min-w-[...]`).

---

## 6. Components to use

Don't rebuild these. If one is missing a variant, extend it in place.

| Need                                         | Use                                                                                       |
| -------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Page width                                   | `components/layout/Container`                                                             |
| Numbered public section ("§ 3 How it works") | `components/layout/Part`                                                                  |
| Button                                       | `components/ui/Button`: `variant` = `primary`, `quiet` or `danger`; `size` = `md` or `sm` |
| Link that looks like a button                | `buttonClasses(variant, size)` from `components/ui/buttonStyles`                          |
| "→" that nudges on hover                     | `Arrow`                                                                                   |
| Text, password, select inputs                | `TextField`, `PasswordField`, `SelectField` from `components/form/Field`                  |
| Form-level error or notice                   | `components/form/FormAlert` (shows the request ID for API errors)                         |
| Server 422 messages next to fields           | `applyServerErrors`                                                                       |
| Value to copy (invite links)                 | `components/CopyField`                                                                    |
| Cited text                                   | `components/document/Marker`                                                              |
| Caution / not covered / retired              | `components/document/RedlineNote`                                                         |
| Employee status                              | `employees/StatusPill`                                                                    |
| Number that counts up                        | `components/CountUp`                                                                      |
| Animate once on scroll                       | `hooks/useInView` + `data-in-view`                                                        |
| Respect reduced motion in JS                 | `hooks/useReducedMotion`                                                                  |
| Dates                                        | `formatDate`, `formatDateTime`, `formatRelative` from `lib/format`                        |
| Join classes                                 | `cn` from `lib/cn`                                                                        |
| Leave out empty optional fields in a request | `compact` from `lib/compact`                                                              |

Buttons:

- **One `primary` per area.** Everything else is `quiet`. Destructive actions are `danger` and always confirmed first.
- Labels are verbs that say what happens: "Invite and get link", "Disable account", "Create company". Not "Submit", "OK" or "Click here".
- While working, the label changes ("Inviting…") and the button is disabled. No spinners.

---

## 7. Screen states

Every screen that loads data handles all of these:
`₹
| State                     | How                                                                                                                                                                                                                                              |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Loading**               | A short mono line: `<p role="status" className="font-mono text-sm text-ink-muted">Loading employees…</p>`. No spinners, no grey skeleton blocks. Keep old data visible while new data loads (`placeholderData: keepPreviousData`, faded to 60%). |
| **Empty**                 | Say what's missing and what to do next: "No employees yet. Invite people one by one, or import a CSV."                                                                                                                                           |
| **No results**            | "No one matches these filters." plus a **Clear filters** button.                                                                                                                                                                                 |
| **Error**                 | `FormAlert` with the server's message and its reference ID. Offer **Try again** where retrying makes sense.                                                                                                                                      |
| **Not found / no access** | Plain words, not codes: "We couldn't find this employee in your company." / "This part is for your HR team."                                                                                                                                     |
| **Success**               | A short `sonner` toast for quick actions ("Password changed."); a full result view for actions with output (invite link, import summary).                                                                                                        |

---

## 8. Forms

- Validate in the browser with `zod` + `react-hook-form`, using the **same limits as the backend schema** (e.g. passwords at least 10 characters, names up to 150/200). Name the backend file in a comment.
- Put field errors under the field, in `text-redline`, linked with `aria-describedby`. Use `FormAlert` only for errors that belong to no single field.
- Show server messages next to the right field when the server names one (409 "email already exists" goes under Email; 422 details through `applyServerErrors`).
- Always set `autoComplete` (`username`, `current-password`, `new-password`, `email`, `name`, `organization`, `off`).
- Passwords: `PasswordField` with show/hide, a hint with the rule, and a "Repeat password" field for new passwords.
- Optional fields go in a `<details>` "More details (optional)" block.
- Empty optional fields are left out of the request, not sent as `""` (`compact`).
- `noValidate` on forms; our messages replace the browser's.

---

## 9. Words

Write for HR people and employees, not engineers.

- **Plain and short.** "Your session ended. Please log in again." Not "401 Unauthorized".
- **Say what happens next:** "Disabling logs Priya out straight away and blocks new logins. Nothing is deleted."
- **Use people's first names** in confirmations and results: "Priya is invited."
- **Names for things:**

  | Say                         | Not                                     |
  | --------------------------- | --------------------------------------- |
  | In force / Retired          | Active / Superseded (on business pages) |
  | Access: Employee / HR admin | role: employee / hr_admin               |
  | Invite link                 | token, URL                              |
  | Not covered. Ask HR.        | No results / null                       |
  | Reference: req_…            | Request ID / trace                      |

- **Never** blame the user ("You entered an invalid…"). Say what's needed ("Enter a valid email address.").
- **Be honest about what isn't built:** show "soon" tags; never fake data or features. Sample content says "Sample answer" or "Preview".
- **Zentrova is fictional:** say so wherever demo content appears.

---

## 10. Motion

- Motion explains something (a highlight being drawn, a pile clearing, a step changing). It is never decoration.
- 150–200ms for hovers and small changes, up to about 1.3s for drawing a line. `ease-out`. No bounce, except the one "stamp" landing.
- Scroll animations play **once**, through `useInView` and the classes in `routes/home/home.css` (`ink-draw`, `rise`, `ink-sweep`…).
- Anything that moves by itself for more than 5 seconds has a **Pause** button (like the product preview).
- `prefers-reduced-motion` gets the final frame straight away. The global rule in `styles/index.css` handles CSS; check `useReducedMotion` for anything run by JavaScript.
- Content must make sense with motion off: never hide text that only an animation reveals.

---

## 11. Accessibility (required, not optional)

- Everything works with a keyboard: tab order follows reading order, and the green focus ring is never removed.
- Clickable things are `<button>` or `<a>`/`Link`, never a `div` with `onClick`.
- Every input has a visible `<label>`. Icon-only buttons have `aria-label`.
- Tabs use `role="tablist"`/`tab`/`tabpanel` with `aria-selected` and arrow keys (see `Countries`). Toggle buttons use `aria-pressed`. The current menu item or step uses `aria-current`.
- Live changes are announced: `aria-live="polite"` for results and counts, `role="alert"` for errors, `role="status"` for loading.
- Tables have a `<caption>` (can be `sr-only`) and `scope="col"` headers.
- Decorative SVG and duplicate visuals are `aria-hidden`. Meaningful SVG has `role="img"` and a `<title>`.
- Hit areas are at least 34px tall on touch screens.
- Pages have a "Skip to content" link where there is a long header (home page).

`eslint-plugin-jsx-a11y` catches part of this; the rest is checked in review.

---

## 12. Data display

- **Tables** for lists people scan and compare (employees, policies): `sheet` box, mono uppercase headers, `border-b border-rule` rows, name column in serif with the email or code under it in mono, `hover:bg-paper` rows.
- The row's main name is a real `Link` to the detail page.
- Codes, versions, dates and IDs are mono. Numbers in columns use `tabular-nums`.
- Missing values show "—", never blank or "null".
- Dates: "20 Nov 2026" (`formatDate`), "3 days ago" for last activity (`formatRelative`), with the time when it matters ("works until 27 Nov 2026, 10:00").
- Countries show their name ("United Kingdom"), not the code, outside of forms and filters.
- Filters live in the URL (`useSearchParams`), so Back works and views can be bookmarked.

---

## 13. Code rules for UI

- Colours, fonts, radii only through tokens and Tailwind classes. Inline `style` only for computed values (`--d`, `--w`, widths).
- Content that describes the product lives in one data file per page (like `routes/home/content.ts`), not scattered through components.
- API types come from `src/api/schema.d.ts` (`make web-types`); never hand-write a type the API already defines.
- Every new screen gets tests for its main path, its empty/error states and its permission rules (`src/test/render.tsx` + `src/test/mockApi.ts`).

---

## 14. Before you finish a screen

- [ ] Uses only tokens and the components in §6; nothing from §2.
- [ ] Looks right in light **and** dark, at 360px and at desktop width.
- [ ] Loading, empty, error and no-access states (§7) are all there.
- [ ] Works with the keyboard alone; focus is always visible.
- [ ] Words follow §9: plain, honest, no jargon.
- [ ] Motion respects reduced motion and can be paused if it loops.
- [ ] `make web-check` passes (lint incl. design rules, types, tests, build).
- [ ] Added to `/styleguide` if it's a new reusable component.

---

## 15. Enforced automatically

| Rule                                                                 | Where                                                                           |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Only token colours; no gradients, blur, heavy shadows, gradient text | `eslint/design-rules.js` (+ its test) and `@theme` resets in `styles/index.css` |
| Accessibility basics                                                 | `eslint-plugin-jsx-a11y`                                                        |
| No engineering jargon on the home page                               | `routes/home/HomePage.test.tsx`                                                 |
| Strict types, no unused code                                         | `tsc` strict + `typescript-eslint` strict                                       |
| Formatting                                                           | Prettier                                                                        |

All of these run in `make web-check`, pre-commit and CI.
