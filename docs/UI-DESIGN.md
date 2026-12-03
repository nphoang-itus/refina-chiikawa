# UI and UX redesign brief

This brief is for redesigning the refina frontend. The current UI works and is wired to the real API, but it is a plain single-column page. The goal is a polished desktop web app, because judges open it on a laptop; it must still work on phones.

You have wide freedom. Layout, navigation, visual style, component structure, motion and the flow between steps are yours to decide. Only the rules in "Must keep" are fixed. Everything else in this file is context.

Behaviour and scope come from [SPEC-en.md](SPEC-en.md) and the feature files [F1](features/F1-home-and-session.md), [F2](features/F2-practice.md), [F3](features/F3-text-check.md), [F5](features/F5-persuasion-and-leaks.md), [F8](features/F8-accounts-and-progress.md), [F9](features/F9-lessons-quiz-and-mastery.md) and [F10](features/F10-real-event-library.md). Read their screen and display sections before you start. If a design idea needs a behaviour change, propose it to the owner first (AGENTS.md §5).

## Goals

- **Desktop first:** designed at 1280 px. Uses the width well, for example side-by-side reading and deciding, or a summary column next to the report.
- **Phone:** still usable, with clear hierarchy and one obvious next action.
- **Calm and trustworthy:** this is a learning tool about money and misinformation, so the tone is calm rather than flashy.
- **Fast to understand:** a first-time visitor reaches either flow without onboarding. A judge understands what happened in a report at a glance.

## Must keep

These rules come from the SPEC, the feature files, or security. Do not drop them.

### Product rules

- **Home:**
  - The two actions (“Thử trước khi đầu tư”, “Kiểm tra thông tin”) have equal size, weight and colour. Neither is primary.
  - No onboarding, quiz or required login before either action. Google sign-in is an optional app-bar entry.
- **Practice:**
  - The favourable and adverse outcomes always appear together, with the simulation note. Nothing (no colour, arrow or ordering emphasis) may suggest which one is more likely.
  - Consequences appear before the optional reason question.
- **Report:**
  - Verdict badges use fixed labels and must not rely on colour alone.
  - There is no green “safe” state.
  - A “confirmed” badge never colours the whole card or page.
  - “Chưa đủ bằng chứng” must not look like a failure. A busy or failed run must look different from a finished report.
- **Real event:** before the choice, nothing from after the decision date (no later closes, no outcome text). The order form shows only the fields of the user's order level, says what the app sets for them, and from the `limit` level shows the band, tick and lot before input; it explains invalid input. Concept cards and term explanations are short and never block the wait or decline choice. The result carries the historical and simulation labels; no colour or wording says the choice was right or wrong.
- **Lesson and quiz:** the AI or authored label is visible; quiz answers show correct or incorrect with the explanation, never a total score, grade or progress-to-readiness meter. Mastery uses its three text labels with the mastery note.
- **Account:** the sign-in notice and reason-storage sheets are in-page panels with equal-weight buttons; deleting the account needs a confirm panel.
- **Waiting screen:** a stage is shown as active or done only from the `stage` the server returns. No timer-driven progress or fake animation of progress.
- **Fixed copy on screen:**
  - The disclaimer (`common.disclaimer`) is visible on the home, practice and report screens.
  - The scope note (`check.scope`) is visible on the check and report screens.
  - When a report is incomplete, its incomplete text is prominent.
- **Consent:** an in-page panel, never a browser `alert` or `confirm`. Shown before the first request that sends user text to the AI.
- **Branding:** no MoMo name, logo or brand colours anywhere.
- **No advice in design:** no visual language of buy/sell advice, price targets, risk scores or “safe” approval.

### Technical rules

- **Copy:**
  - Every visible string comes from `frontend/src/copy/vi.json` through `t()`. You may add keys and reword UI copy.
  - Texts quoted verbatim in SPEC §7 or named with exact Vietnamese text in the feature files must stay word for word.
  - Keys sent by the server must keep existing: `verdict.*`, `explain.*`, `limit.*`, `evidence.*`, `signal.*`, `leak.*`, `claim.*`, `summary.*`, `check.*`, `error.*`. `tests/copy.test.ts` lists them.
- **Rendering:** render data as text only. `dangerouslySetInnerHTML` is banned. Links to sources open with `rel="noopener noreferrer"` and only for `https:` URLs.
- **CSP is `default-src 'self'`:**
  - no external fonts, scripts, images or CDNs; bundle any font or icon with the app;
  - no inline `<script>` and no `on…=` attributes;
  - inline styles are allowed.
- **Storage:** nothing goes in `localStorage`, `sessionStorage` or IndexedDB. Consent, pasted text and practice state live in memory only.
- **Accessibility and layout:**
  - usable from 360 px wide with no horizontal page scroll;
  - touch targets at least 44 × 44 px;
  - body text at least 16 px;
  - semantic headings in order, `<label>` for every input, visible focus.
- **Config numbers:** numbers marked *(config)* come from `GET /api/scenarios` → `client` and `budget`, never from frontend constants.
- **API and logic:**
  - API types come from the generated `frontend/src/api/schema.d.ts`.
  - Keep the API client, polling hook and maths behaviour (`api/`, `lib/maths.ts`, `lib/text.ts`); restyle around them.
  - The browser maths must keep matching `shared/maths_cases.json`.
- **Libraries:**
  - The stack is React, TypeScript, Vite and Tailwind.
  - Approved: Be Vietnam Pro through `@fontsource/be-vietnam-pro`, Bricolage Grotesque through `@fontsource/bricolage-grotesque`, Open Peeps illustrations (CC0) and icons from `lucide-react` (ARCHITECTURE §2, §8). Components stay small and own, in the shadcn/ui style; no component library.
  - Any other new library must be small, work offline under the CSP and have a clear reason. Ask the owner before adding it, then record it in [ARCHITECTURE.md](ARCHITECTURE.md) §2 and §8.

## Free to change

- Visual language: colour palette (within the verdict rules above), typography, spacing, radius, shadows, light or dark theme, illustrations made in code or bundled.
- Navigation: app bar, bottom bar, tabs, step flows, sheets, sticky action areas, desktop side panels.
- How practice is paced. For example, split it into steps or keep it on one screen, as long as consequences come before the reason question.
- How the report is organised and progressively disclosed, as long as every section listed in F3 “Layout” is still reachable.
- The `components/` and `components/ui/` structure, screen file layout, Tailwind tokens in `styles.css`.
- Non-normative UI copy: labels, hints, empty states.

## Where things are

| Path | What |
| --- | --- |
| `frontend/src/App.tsx`, `lib/router.ts` | Hash routes: `#/`, `#/path`, `#/practice/<id>`, `#/event/<id>`, `#/lessons/<id>`, `#/check`, `#/report/<id>` |
| `frontend/src/screens/` | Home, Practice (list, scenario, transfer), Check, Report (waiting, failed, report) |
| `frontend/src/components/` | Page layout, disclaimer, consent sheet, evidence list and verdict badge; `ui/` holds button, sheet, alert |
| `frontend/src/styles.css` | Tailwind entry and colour tokens |
| `frontend/src/copy/vi.json` | All visible text |
| `frontend/src/api/` | Client, generated types, `useAppConfig`, `useReviewRun` |
| `frontend/tests/` | Vitest: maths table, copy keys, client, report rendering, home |

## Running and checking

- **Dev:** run the backend (`cd backend && uv run --locked uvicorn app.main:create_app --factory --reload`) and the frontend (`cd frontend && pnpm dev`), then open http://localhost:5173.
  - Without provider keys, practice works fully and a text check ends in the busy state.
  - A real report needs keys and spends credit, so keep it to a few runs. A report can also be previewed with the fixture in `tests/report.test.ts`.
- **Production-like:** run `pnpm build`, run the backend only, and open http://localhost:8000. Check the browser console for CSP errors here.
- **Before handing back:**
  - `scripts/check.sh` passes; update tests that assert on markup you changed;
  - screenshots of home, practice (with consequences and a reflection), check, waiting and a report, at about 375 px and 1280 px wide.

## Decisions

- Light theme on a white background, in the style of wise.com (style only, not its content). One bright blue for interaction (buttons, links, selection, focus, progress); a small bright palette (sky, blue, coral, yellow, lilac) for illustrations and tiles only. Body text in Be Vietnam Pro; display headings (h1, h2, feature titles, large numbers) in Bricolage Grotesque 700–800, sentence case; buttons, badges and forms stay in the body font. No green and no pink or magenta anywhere.
- Characters: Open Peeps (CC0) only, black line art on bright tint shapes, decorative (`aria-hidden`). Used on home, practice cards, chat avatars and the waiting, busy and expired screens; never next to a verdict or an outcome, and never as a happy or sad cue.
- Motion: 150 ms transitions on hover, selection and the guide illustration swap only, none under `prefers-reduced-motion`. No spinner or animation on the waiting screen; the active stage is a static ring and its label.
- Practice runs as four steps (read, decide, outcomes and reason, reflection) with a stepper that reopens reached steps. On desktop the scenario stays in a fixed side column; on phones it collapses under “Xem lại tình huống” after the read step.
- The report summary keeps the fixed sentence and adds a short outline of the checked facts with their badges, linking to each claim. No verdict counters or score-like tiles.
- Consent buttons (“Đồng ý và tiếp tục”, “Không đồng ý”) have equal visual weight.
- Desktop-first: designed at 1280 px, desktop layouts from 1024 px, content up to about 1200 px wide; phones from 360 px still work.
- Home is one long page: hero (purpose on the left, the two equal actions on the right), introduction (problem, solution, goal), guide (steps on one side, a code-drawn illustration on the other), how the check works, and help (questions and answers). The app bar links to the two flows, the guide and help. Every page ends with a fintech-style site footer on the dark band (brand with two short facts, columns for features, learning and data; disclaimer, demo note and back-to-top link below).

Work on a branch named `phase/7-ui-redesign` from the latest `main`, with tasks P7.9–P7.13 in [CHECKLIST.md](CHECKLIST.md), and follow [AGENTS.md](../AGENTS.md) for commits and reporting.
