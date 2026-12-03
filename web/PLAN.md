# Frontend plan

Status: **plan only, no code yet.** In the main build order the frontend is step 6. Before any code there is a design mockup (PR 0, below), which needs approval first.

Everything frontend-related lives in this `web/` folder.

---

> The working rulebook for screens (tokens, components, states, forms, words, accessibility, checklist) is [`UI-UX-RULES.md`](UI-UX-RULES.md). This section records the design decisions behind it.

## 1. Design direction: "the annotated policy handbook"

The product is about trusted documents, so the UI looks like a well-printed company handbook that someone has annotated, not like a chatbot or a SaaS template.

- Answers are typeset like a document page with **footnotes** (mono superscripts ¹ ²).
- Cited passages appear with a **marker-yellow highlight**, the way a person marks a printed policy.
- Superseded versions and "not covered" notes appear in **rust red-line**, like an editor's margin note.

This one idea runs through every page.

### 1.1 Palette

All colors are tokens in `src/styles/tokens.css`. Raw Tailwind color classes are not allowed.

| Token              | Light ("paper") | Dark ("night reading")   | Used for                                   |
| ------------------ | --------------- | ------------------------ | ------------------------------------------ |
| `paper`            | `#F6F4EE`       | `#161513`                | Page background                            |
| `sheet`            | `#FCFBF8`       | `#1E1D1A`                | Answer page, panels, tables                |
| `rule`             | `#E4E0D6`       | `#2E2C28`                | 1px lines (used instead of shadows)        |
| `ink`              | `#1C1B19`       | `#ECE8DF`                | Body text                                  |
| `ink-muted`        | `#6B675E`       | `#9B968B`                | Secondary text                             |
| `ledger` (primary) | `#1E4D3A`       | `#8CC3A8`                | Buttons, links, focus ring                 |
| `ledger-hover`     | `#163B2C`       | `#A9D4BE`                | Hover                                      |
| `marker`           | `#FCE68A`       | `#F5DC7A` at 22% opacity | Cited text, current selection              |
| `redline`          | `#B4441C`       | `#E58A63`                | "Not covered, ask HR", superseded versions |
| `danger`           | `#A3271F`       | `#EF8077`                | Delete, failed jobs                        |
| `ok`               | `#2F6B3F`       | `#86C79A`                | Job done, invite sent                      |

Text contrast must pass WCAG AA in both themes. The `/styleguide` page checks this.

### 1.2 Typography

All three typefaces are free and self-hosted via `@fontsource`.

| Role            | Typeface               | Where                                                                  |
| --------------- | ---------------------- | ---------------------------------------------------------------------- |
| Document voice  | **Newsreader** (serif) | Headings, questions, answer text, wordmark                             |
| Interface       | **Instrument Sans**    | Buttons, forms, navigation, tables                                     |
| Reference marks | **IBM Plex Mono**      | `ZT-HR-002`, `v3.0`, `§4.2`, footnote numbers, job stages, request IDs |

Answers are set at a reading width of about 68 characters, with a generous line height.

### 1.3 Shape and motion

- Corner radius is 2–4px.
- Thin 1px rules separate content. Almost no shadows are used.
- Generous margins with an editorial grid. Layouts are left-aligned, not centered.
- Transitions run 150–200ms with ease-out and no bounce. `prefers-reduced-motion` is respected.
- Icons (lucide, 1.5 stroke) appear only where they carry meaning, never as decoration.

### 1.4 Banned (reject in review)

- Gradients, glassmorphism or blur, glows, neon, and any purple, indigo or violet
- ✨ sparkle, robot or magic-wand icons, "AI-powered" badges, emoji, gradient text
- Chat bubbles with avatars, and the three-dot "typing" indicator
- Centered hero with a product mockup, three feature cards with icons in circles, bento grids, rows of tech logos
- Default Tailwind palette classes (`bg-slate-*`, `text-teal-*` and so on), and the stock shadcn look
- Split-screen auth pages with illustrations
- "Corporate Memphis" people (giant limbs, odd skin colours), blob or 3D characters, AI-generated or stock illustrations. Characters are allowed only as ink line drawings in the landing story (§4.1).
- Marketing words: unlock, supercharge, seamless, empower, revolutionize, effortless

### 1.5 Enforcement

- **Tokens:** every color comes from `tokens.css` through the Tailwind v4 `@theme`.
- **ESLint:** a rule fails the build on raw Tailwind color classes (`(bg|text|border|ring)-(slate|gray|zinc|blue|indigo|purple|violet|teal|…)-\d+`).
- **`/styleguide`:** a dev-only page that shows every token and component in both themes.
- **Playwright visual snapshots** of the key pages in light and dark, so visual changes show up in PRs.

---

## 2. Tech stack

The latest stable versions are installed at scaffold time and pinned in `pnpm-lock.yaml`.

| Concern      | Choice                                                                                 | Why                                                       |
| ------------ | -------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| Runtime      | Node 24 LTS **in Docker**, pnpm                                                        | Parity rule: nothing installed on the Mac                 |
| Framework    | React (SPA) + Vite                                                                     | A static build for Vercel; the API is FastAPI             |
| Language     | TypeScript, `strict: true`                                                             | Mirrors mypy strict                                       |
| Styling      | Tailwind CSS v4, theme from tokens                                                     | One place for design decisions                            |
| Primitives   | Radix (through shadcn/ui source, fully restyled)                                       | Accessibility without the stock look                      |
| Fonts        | `@fontsource` (Newsreader, Instrument Sans, IBM Plex Mono)                             | Self-hosted, keeps the CSP simple                         |
| Icons        | lucide-react                                                                           | Used sparingly                                            |
| Routing      | React Router                                                                           | Role guards, lazy-loaded routes                           |
| Server state | TanStack Query                                                                         | Caching, retries, polling ingestion jobs                  |
| API types    | openapi-typescript                                                                     | Generated from FastAPI `/openapi.json`; CI fails on drift |
| HTTP         | openapi-fetch                                                                          | Small typed client                                        |
| Forms        | react-hook-form + zod                                                                  | Validation that mirrors the Pydantic rules                |
| Notices      | sonner, restyled as ruled notes with the `request_id`                                  | Error toasts trace back to the logs                       |
| Unit tests   | Vitest + Testing Library + MSW                                                         |                                                           |
| E2E          | Playwright (smoke test, visual snapshots, `@axe-core/playwright`)                      | Runs against the full compose stack                       |
| Lint         | ESLint (typescript-eslint, react-hooks, jsx-a11y) + Prettier + `tsc --noEmit`          | Runs in pre-commit and CI                                 |
| Hosting      | Vercel (free), preview deploy per PR                                                   | Security headers and CSP in `vercel.json`                 |
| Errors       | Sentry browser SDK (free tier)                                                         | Same project as the backend                               |
| Config       | `VITE_API_BASE_URL`, `VITE_SENTRY_DSN`, read through `src/env.ts` and checked with zod |                                                           |

**Deliberately not used:**

- **Next.js:** a separate API plus a static SPA is enough.
- **Redux or Zustand:** TanStack Query holds server state, and context covers the rest.
- **axios.**
- **MUI and other CSS-in-JS libraries.**
- **Any paid service.**

---

## 3. Auth (ADR to write: `docs/adr/00X-frontend-auth-storage.md`)

The backend issues a bearer JWT that lasts 60 minutes and has no refresh token. The web app (Vercel) and the API (HF Spaces) are on different sites. Cookies would therefore need `SameSite=None`, and browsers that block third-party cookies would break that.

**Decision:** keep the token in memory, mirrored to `sessionStorage` so a page reload doesn't log the user out. Use `expires_in` to redirect to login shortly before expiry. A strict CSP limits the XSS risk. The ADR records the httpOnly-cookie option and why it was rejected.

---

## 4. Pages

12 pages now, plus 2 in step 8.

| #   | Route                                         | Who          | Needs backend                             |
| --- | --------------------------------------------- | ------------ | ----------------------------------------- |
| 1   | `/` landing                                   | Public       | `POST /auth/demo-login` (new)             |
| 2   | `/login`                                      | Public       | exists                                    |
| 3   | `/signup`                                     | Public       | exists                                    |
| 4   | `/accept-invite?token=`                       | Public       | exists                                    |
| 5   | `/ask`                                        | Employee, HR | `POST /chat` (step 6)                     |
| 6   | `/profile`                                    | Employee, HR | exists (`/auth/me`, change password)      |
| 7   | `/admin/documents`                            | HR           | exists (+ DELETE from step 4)             |
| 8   | `/admin/documents/:id`                        | HR           | exists (+ versions list from step 4)      |
| 9   | `/admin/employees`                            | HR           | exists                                    |
| 10  | `/admin/employees/:id`                        | HR           | exists                                    |
| 11  | `/admin/insights`                             | HR           | `query_logs` endpoint (new, after step 7) |
| 12  | `*` not found / error                         | All          | —                                         |
| 13  | `/leave`                                      | Employee     | step 8                                    |
| 14  | apply-for-leave (with mandatory confirm step) | Employee     | step 8                                    |

Logged-in users who open `/` go straight to their home page: `/ask` for employees, `/admin/documents` for HR.

**App shell:** a left column (navigation that depends on role) and a thin top rule with the company name, the user menu and the theme toggle. On phones the left column becomes a drawer.

### 4.1 Landing `/`

An editorial layout, not the usual template.

1. **Header:** serif wordmark with a §-style mark, and plain Log in / Sign up links.
2. **Opening:** a left-aligned serif headline, "Every answer comes with its page number.", one sentence below it, and two plain buttons: _Open the demo as an employee →_ and _as HR →_.
3. **Why this exists (animated story with characters).** A short scroll-driven story, so a visitor understands the problem before seeing the product. Two recurring characters:
   - **Aarav**, a new joiner in Zentrova's Bengaluru office
   - **Meera**, in HR

   Four scenes:
   1. _Day 3. Fourteen PDFs. One simple question._ Aarav wants to plan a December trip and is buried in open policy PDFs. The pages pile up as you scroll.
   2. _Meera has answered this before. Forty times._ The same question lands on Meera's desk again, as message slips stacking up beside her.
   3. _The old answer is still out there._ Aarav finds Leave Policy v2.1 in an old email: "30 days". A rust red line strikes it through, because it was superseded.
   4. _45 days. §5.1, page 4._ Aarav asks PolicyPilot. The answer types itself in with a footnote, the marker sweeps across the cited line, and Meera's pile of slips clears.

   **Art direction:**
   - Single-weight ink line drawings on paper, slightly hand-made, with marker yellow as the only accent in each scene.
   - Built as SVG React components so they follow the light/dark theme.
   - Option: start from a CC0 hand-drawn set (e.g. Open Peeps) restyled to ink, or draw them in code.

   **Animation:**
   - Strokes draw in (`stroke-dashoffset`), slips stack, the marker sweeps, the red line strikes.
   - Driven by scroll: CSS scroll-driven animations, with an IntersectionObserver fallback.
   - Each scene has its caption as real text, and the SVGs have titles, so the story works without the pictures.
   - With `prefers-reduced-motion`, each scene shows its final frame and nothing moves.

4. **The product working:** a real Zentrova policy excerpt on the left, with a question and footnoted answer on the right. Hovering a footnote marks the matching sentence in yellow. It is built from real components fed with static data.
5. **"What it won't do":**
   - It won't guess.
   - It won't show you another company's data.
   - It won't quote last year's policy.
   - It won't send your records to the model.
6. **Test report:** eval results set as a dated, printed-style table (questions, retrieval hit rate, answer accuracy). It stays hidden until step 7 produces real numbers.
7. **Colophon:** the stack and architecture written up the way a book credits its typefaces and printer, with a small line-drawn diagram (React → FastAPI → Postgres/pgvector → Groq).
8. **Footer:** GitHub, ADRs, "Zentrova Technologies is fictional", license.

### 4.2 Ask `/ask`

A document, not a chat.

- **Question:** set as a serif heading.
- **Answer:** a paragraph with superscript footnote numbers. The footnotes below read like `ZT-HR-002 Leave Policy · v3.0 · §4.2 · p.7`.
- **Source pane:** clicking a footnote opens the original passage with the cited lines in yellow. The heading path appears as a breadcrumb, with a download link to the document.
- **Loading:** the real stages appear in small mono text: _searching 14 policies → reading 6 passages → writing_.
- **Not covered:** a rust margin note says "Not covered in Zentrova's policies. Ask HR: …". It never shows a guessed answer.
- **Country tab:** "Answering for India + company-wide".
- **History:** questions from this session sit in a left column styled like a table of contents. History is client-side only, since there is no conversations table.

### 4.3 Documents `/admin/documents`

Laid out as a document register.

- **Each row:** mono code, serif title, mono version, status as text, and the upload date.
- **Superseded versions:** rust with a strikethrough.
- **Upload dialog:** after the 202 response, ingestion progress appears as a stage checklist (Parsing → OCR → Chunking → Embedding) that polls `/jobs/{id}`.
- **Actions:** replace version, and delete with a typed confirmation.

### 4.4 Document detail `/admin/documents/:id`

- **Header:** metadata and version history.
- **Chunk inspector:** the document text with chunk boundaries drawn as numbered rulers in the margin, like proofreading marks. Clicking a chunk shows its section path, country tag, word count and embedding model.

### 4.5 Employees `/admin/employees` and `/:id`

- **List:** a dense, quiet table with mono IDs, a sticky header, search, filters (country, department, status) and server pagination.
- **Invite:** a dialog to invite an employee.
- **CSV import:** a preview step, then a result summary (created / skipped / errors with row numbers).
- **Detail page:** edit fields, resend the invite, and see the account status.

### 4.6 Auth pages

- One narrow column on paper with the serif wordmark. No illustration.
- Errors appear inline under the form fields.
- The login form makes no hints about the password policy (this mirrors the backend).

### 4.7 Error / 404

A plain page that shows the `request_id` in mono so a failure can be traced in the structlog output.

---

## 5. Folder layout

```
web/
  PLAN.md
  package.json  pnpm-lock.yaml  vite.config.ts  tsconfig.json
  eslint.config.js  .prettierrc  vercel.json  Dockerfile  .env.example
  src/
    main.tsx  App.tsx  env.ts
    styles/       # tokens.css, fonts.css, base.css
    api/          # schema.d.ts (generated), client.ts, hooks per resource
    auth/         # token store, AuthProvider, RequireRole
    routes/       # landing, auth/, ask/, admin/documents/, admin/employees/, profile, styleguide (dev only)
    components/
      ui/         # restyled Radix primitives (button, dialog, input, table, …)
      document/   # Footnote, SourcePane, MarkerHighlight, RedlineNote, StageList, ChunkRuler
      layout/     # AppShell, SideNav, TopRule
    lib/          # errors (backend {code,message,request_id} → notice), format
  tests/
    unit/         # vitest + msw
    e2e/          # playwright smoke, visual snapshots, axe
```

---

## 6. Running it (Docker only)

- **Compose:** a `web` service built from `web/Dockerfile` (Node 24 LTS pinned by digest) runs `vite --host` on port 5173. Source is bind-mounted and `node_modules` sits in a named volume.
- **Make targets:**
  - `make web`: start the dev server
  - `make web-shell`
  - `make web-lint`, `make web-test`, `make web-e2e`
  - `make web-types`: regenerate `schema.d.ts` from the running API
- **CORS:** add `http://localhost:5173` and the Vercel domain to `CORS_ORIGINS`.
- **CI:** a `web` job runs lint, typecheck, unit tests, a types-drift check and the build. The e2e job brings up the compose stack, runs `make seed`, then runs Playwright.

---

## 7. Backend work this plan depends on

1. `DELETE /documents/{id}` and a versions list (rest of step 4)
2. `POST /chat` returning answer, citations `[{chunk_id, document_code, title, version, section, page}]`, a `found` flag and the country scope (step 6). Non-streaming JSON first, because it is validated by Pydantic. Add SSE later only if waiting for answers feels slow.
3. `POST /auth/demo-login?role=` behind a config flag. The demo tenant is read-only for HR (uploads and deletes return a friendly error), and demo chat gets a tighter rate limit.
4. A `query_logs` summary endpoint for Insights (after step 7)

---

## 8. Build order (one PR each)

0. **Design mockup:** done for the landing page (`web/design/landing.html`; deleted once the React landing page exists). It doesn't yet include the §4.1 story scenes.
1. `chore(web)`: **done** except the Vercel deploy (needs the GitHub repo). Includes the scaffold, Docker service, Make targets, lint and format with design rules, tokens and fonts, `/styleguide`, CI steps, generated API types and `vercel.json`.
2. `feat(web)`: **done**. Login, company signup, accept-invite, one-click demo login (API `POST /auth/demo-login`, behind `DEMO_LOGIN_ENABLED` / `VITE_DEMO_LOGIN`, refused in prod), session in memory + sessionStorage with auto-expiry, route guards, role-aware app shell, `/app` welcome and `/app/profile` with change password.
3. `feat(web)`: documents register, upload and job progress, document detail and chunk inspector
4. `feat(web)`: **done**. `/app/employees` (search, status/role/country filters in the URL, pagination), invite with copyable link, CSV import with per-row errors and downloadable invite links, detail page with role change, disable/re-enable (confirmed) and new invite links; HR-only guard. API CORS now allows PATCH.
5. `feat(web)`: Ask screen with footnotes and source pane (together with backend step 6)
6. `feat(web)`: **done** (built early). Business-only home page: animated product preview, character story, how it works, try-it questions, example answer, per-country answers, who it helps, promises, HR register.
7. `test(web)`: Playwright smoke test, visual snapshots and axe in CI
8. Later: Insights (after step 7), Leave (step 8)

## 9. Open decisions

- Build PRs 1–4 alongside backend step 5, or strictly after step 6?
- Confirm the token-in-memory auth approach (ADR).
- Final product name and wordmark. PolicyPilot is the working name.
