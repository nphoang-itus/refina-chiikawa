# refina — Work checklist

**Authority:** [SPEC-en.md](SPEC-en.md) > [features/](features/README.md) > [ARCHITECTURE.md](ARCHITECTURE.md) > this file. This file only orders the work. It never adds or changes behaviour: if a task here disagrees with a document above it, that document wins and this file is fixed.

## How to use this file

- Tasks have stable IDs (`P3.4`). Reference them in branch names, commits and PRs.
- Tick a task only when its **Done when** holds and `scripts/check.sh` passes. A screen that exists but is not wired to the real API is not done (SPEC §10).
- Each feature's own acceptance list (F1–F11) is the detailed test list; a task that implements a feature is done only when the matching acceptance items pass.
- Keep secrets out of every commit, log, issue and chat. Anything that spends credit is opt-in and stays within the caps.
- When a task changes a decision in a higher document, fix that document in the same change (SPEC-en and SPEC-vi together).

## Phase overview

```mermaid
flowchart LR
    P0[P0 Repo setup] --> P2[P2 Backend core]
    P1[P1 Feasibility gate] --> P9[P9 Deploy]
    P2 --> P3[P3 Safety and budget]
    P3 --> P4[P4 Practice API]
    P2 --> P5[P5 Text utilities]
    P3 --> P6[P6 Verification and reviews]
    P5 --> P6
    P0 --> P7[P7 Frontend]
    P4 --> P7
    P6 --> P7
    P8[P8 Content] --> P4
    P8 --> P6
    P3 --> P13[P13 Accounts]
    P4 --> P14[P14 Lessons and quiz]
    P13 --> P14
    P8 --> P14
    P14 --> P15[P15 Real events]
    P1 --> P15
    P13 --> P7
    P14 --> P7
    P15 --> P7
    P14 --> P16[P16 Progressive practice]
    P15 --> P16
    P16 --> P7
    P7 --> P9
    P9 --> P10[P10 Evaluation]
    P10 --> P11[P11 Release acceptance]
    P11 --> P12[P12 Submission]
```

Parallel tracks that do not block each other:

| Track | Phases |
| --- | --- |
| Infrastructure and access | P1, then P9 |
| Backend | P2 → P3 → P4, P5 → P6; P3 → P13; P4 + P13 → P14 → P15 → P16 |
| Frontend | P7.1–P7.4 can start on mocked API responses; P7.5–P7.8 need the real endpoints; P7.14–P7.18 need P13–P15 endpoints or mocks of them; P7.22–P7.23 need P16 endpoints or mocks of them |
| Content | P8 (scenarios, topics, events, copy, allowlist, filter phrases, prompts, held-out cases) |

If P1 fails, continue P2–P8 with mocks and report the blocker (SPEC §9). Do not call the online-AI release ready until P11 passes.

---

## P0 — Repository and process

- [x] **P0.1 Repo skeleton.** Create the layout from ARCHITECTURE §3 (`backend/`, `frontend/`, `shared/`, `eval/`, `infra/`, `scripts/`) with empty packages.
  Done when: the tree matches ARCHITECTURE §3; `.gitignore` covers `.env`, `*.db`, `node_modules/`, `dist/`, `.venv/`.
- [x] **P0.2 Backend toolchain.** `backend/pyproject.toml` with Python 3.12, FastAPI, uvicorn, pydantic, pydantic-settings, PyYAML, httpx, boto3, trafilatura, lxml, pypdfium2, tzdata; dev: ruff, mypy, pytest, respx, pytest-socket. `uv.lock` committed.
  Done when: `uv sync` works on a clean machine; `pytest` passes a minimal test that verifies network sockets are blocked.
- [x] **P0.3 Frontend toolchain.** Vite + React + TypeScript + Tailwind; small own components in the shadcn/ui style (no component library); ESLint (with a rule banning `dangerouslySetInnerHTML`), Prettier, Vitest. `pnpm-lock.yaml` committed. Scripts: `dev` (proxy `/api`, `/healthz`), `build`, `lint`, `typecheck`, `test`, `gen:api`.
  Done when: `pnpm build` outputs `dist/` with hashed assets and no inline scripts.
- [x] **P0.4 `scripts/check.sh`.** Runs backend `ruff format --check`, `ruff check`, `mypy`, `pytest`, and frontend `pnpm lint`, `pnpm typecheck`, `pnpm test`, then regenerates `api/schema.d.ts` and fails on any diff (ARCHITECTURE §9).
  Done when: it exits non-zero on a deliberate lint error and on a schema drift.
- [x] **P0.5 AGENTS.md.** Instructions for coding agents: document hierarchy, the no-secrets and credit rules, branch and commit rules, `scripts/check.sh` before every push, links to SPEC, features, ARCHITECTURE and this file.
  Done when: README and AGENTS.md both point to SPEC-en as the scope (SPEC §10).
- [x] **P0.6 README (first version).** What the product is, local setup for backend and frontend, how to run checks. Expanded in P12.

## P1 — Feasibility gate (SPEC §9, ARCHITECTURE §13)

Record every result as non-secret evidence in ARCHITECTURE §13. Never paste keys or account identifiers.

- [x] **P1.1 AWS credits.** Confirm in Billing / Cost Explorer that credits cover Bedrock (Nova) and Lightsail; set an AWS Budgets alert. (§13 row 2) Owner decision: the billing account cannot charge real money, so Bedrock usage can only be paid by credits; confirming the Cost Explorer credit line is not required. If calls fail because credits run out, the owner decides then.
- [x] **P1.2 Nova 2 Lite access.** Find the inference profile ID (prefer `apac.`); call it with a synthetic Vietnamese input using Converse + forced tool choice; then with reasoning on for the `evidence` shape. Record whether forced tool choice and reasoning work together. (§13 row 1)
- [x] **P1.3 Prices.** Record Nova 2 Lite input/output prices for `providers.yaml`; derive per-task worst-case cost and the daily cap from the confirmed credit. (§13 row 7) Daily cap set to 1.5 USD (owner approved).
- [x] **P1.4 Bedrock credential.** Create a Bedrock API key or an IAM user limited to `bedrock:InvokeModel` on the chosen profile and model ARNs. Store it only in `~/.config/refina/` locally and in the server `.env`.
- [x] **P1.5 Tavily.** With `include_domains` set to the draft allowlist, run sample Vietnamese queries; record which primary domains return results. (§13 row 3)
- [x] **P1.6 Source readability.** For each allowlisted primary domain: fetch a real disclosure, record HTML vs text PDF vs scanned PDF vs script-rendered, certificate chain problems, and whether an exact sentence can be extracted. Drop unreadable domains. (§13 row 4)
- [x] **P1.7 PDF library.** Compare `pypdfium2` and `pypdf` on 3–5 real Vietnamese disclosure PDFs; pick one and record why. (§13 row 5) No real legacy-font PDF was found; the legacy-font check is tested with a generated fixture in P5.6.
- [x] **P1.8 Gate decision.** If no primary source is findable and readable, report to the owner before building further on the review flow (SPEC §9).
- [x] **P1.10 Google OAuth client.** The owner creates an OAuth client (web application) with the `openid` scope only and the redirect URIs for the local origin and the deployed origin; the agent checks the consent screen settings and records whether any Google account can sign in without a verification review. (§13 row 8; SPEC §9 item 4)
  Done when: a local sign-in with a test Google account completes against the real client, and the result is recorded.
- [x] **P1.11 Price data probe.** Read official daily session prices for 2–3 tickers on each of HOSE, HNX and UPCOM at several past dates from the exchanges' own statistics pages. (§13 row 9; SPEC §9 item 5)
  Done when: matches and mismatches are recorded per ticker and date, with the page used.
- [ ] **P1.12 Price data rights.** The agent drafts a short request to HOSE and HNX asking whether a non-commercial contest demo may show a few cited historical closes; the owner sends it. Record the answer (or no answer) in §13 row 9.
  Done when: the owner decides, with the recorded evidence, whether events show prices or only cited outcome text (F10).
- [x] **P1.9 Source probe script.** Commit `eval/probe_sources.py` (no keys in code or output): Tavily search with `include_domains`, read each result as `fetch` or `search_text`, report format, readability, sentence count and certificate problems per domain. Used by P8.3 and P9.7.

## P2 — Backend core (F1, F6, ARCHITECTURE §4–§7)

- [x] **P2.1 Settings and config.** `settings.py` (environment variables, ARCHITECTURE §6) and `config.py` loading `app.yaml`, `providers.yaml`, `sources.yaml`, `filter.yaml` into Pydantic models.
  Done when: the app refuses to start on any invalid config file, with a clear message.
- [x] **P2.2 SQLite store.** `schema.sql` (ARCHITECTURE §7), WAL, `busy_timeout`, one connection, `asyncio.Lock`, `BEGIN IMMEDIATE` helper, `schema_version` in `meta`, bounded cleanup.
  Done when: concurrent writers in a test never interleave a read-check-write.
- [x] **P2.3 Errors.** Error envelope and codes from the features README; unhandled errors return a generic error with the request ID.
- [x] **P2.4 Middleware.** Request ID, `Origin` check on `POST`/`DELETE` (`403 origin_rejected`), security headers and CSP (F6), `Cache-Control: private, no-store` on API responses.
- [x] **P2.5 Session (F1).** Cookie `refina_session` (HttpOnly, Secure, SameSite=Lax, 24 h fixed), only GET creates, hash stored, `401 no_session` on POST/DELETE without one, `DELETE /api/session` → 204 keeping quota charges.
- [x] **P2.6 Static frontend serving.** Serve `frontend/dist/`: `/assets/*` immutable cache, `index.html` no-cache, API routes take priority.
- [x] **P2.7 `/healthz`.** No provider calls, no credit.
- [ ] **P2.8 Logging.** JSON logs with the allowed fields only (F6 “Logging”).
  Done when: F1 acceptance tests pass.

## P3 — Safety and budget (F6)

- [x] **P3.1 Idempotency.** Key validation, per (session, endpoint, path id), request digest, `pending`/`done`/`failed`, conflict, interrupted after limit.
- [x] **P3.2 Usage reservation.** `budget.reserve()` / `settle()` in call units; uncertain outcomes kept as spent; daily cap per provider; search calls per day.
- [x] **P3.3 Quotas.** Session reviews, session reflections, IP reviews (salted hash, trusted proxy only), one running review per session; charges only on stored reports.
- [x] **P3.4 Kill switch.** `meta` flag, read before every external call; `python -m app.ops kill-switch on|off|status` and `usage`.
- [x] **P3.5 Recommendation filter.** Phrase groups and allowed phrases from `filter.yaml`; word boundaries; diacritic-stripped matching for multi-word phrases only; positive and negative test lists.
- [x] **P3.6 Provider eligibility.** Adapter refuses tasks for any provider with `trains_on_input: true`; no fallback provider.
- [x] **P3.7 Safe fetcher.** Allowlist, https/443, DNS once, public-address check, pinned connection with SNI and `Host`, manual redirects ≤ 3, `trust_env=False`, size and time limits, `%PDF-` detection, optional project CA bundle.
- [x] **P3.8 Bedrock adapter.** Converse with forced tool call, Pydantic validation, one schema retry (reserved separately), boto3 `total_max_attempts: 1`, per-task timeouts and token limits, usage recording, fake adapter for tests.
- [x] **P3.9 Tavily client.** `/search` with `include_domains`, `max_results: 5`, `basic`; timeout; respx-mocked tests.
- [ ] **P3.10 Secret scan test.** Responses and captured logs contain no key values and no fixture input texts.
  Done when: F6 acceptance tests pass.

## P4 — Practice (F2)

- [x] **P4.1 Scenario loader and content checks.** YAML schema, returns in whole basis points, curated coverage, `by_reason` keys, questions end with “?”, filter on `curated`/`reasons`/`transfer`.
- [x] **P4.2 Maths.** `Decimal`, round half up per displayed value; `allocation_pct` to one decimal.
- [x] **P4.3 Shared maths table.** `shared/maths_cases.json` with every row of the F2 table; pytest reads it (Vitest reads it in P7.5).
- [x] **P4.4 `GET /api/scenarios`.** Without `curated`; with presets and bounds.
- [x] **P4.5 `POST /api/practice`.** Validation table, idempotency, consequences.
- [x] **P4.6 Reflection.** `reflect` prompt, span check, length and “?” checks, filter, person-label check; `reflection_mode` and `fallback_reason` table; reflection quota; curated selection by reason then choice.
  Done when: F2 backend acceptance tests pass with the fake adapter.
- [x] **P4.7 Path-ready scenarios.** Scenario schema with `order` and `topic`; the `transfer` block and its checks removed; `GET /api/scenarios` lists scenarios in path order (F2).
- [x] **P4.8 Preset reasons without AI (F2).** A preset reason of authored content is answered from `by_reason` after the choice lead, with `preset_reason`; every preset reason of every scenario and event has an entry; the page asks for AI consent only when text would be sent.
  Done when: F2 content checks pass for every scenario file.

## P5 — Vietnamese text utilities (features README, F4 step 4)

- [x] **P5.1 `normalize`** and digest (F3).
- [x] **P5.2 Span matching.** NFC, strip diacritics with đ→d, lowercase, collapse whitespace, offset map back to the original substring.
- [x] **P5.3 Sentence splitter** with stable sentence IDs; list and block boundaries end sentences.
- [x] **P5.4 Date parser** (F4 date order) and GMT+7 display helper.
- [x] **P5.5 HTML text.** trafilatura (XML) with lxml fallback, in a worker thread; `content_xpath` region for allowlist entries that set it (F4), with the loader validating it.
- [x] **P5.6 PDF text.** Chosen library (P1.7), 20 pages / 10 MB, line joining, legacy-font check at 0.95, scanned PDFs rejected. Generate the fixtures in `backend/tests/fixtures/`: a text PDF, an image-only PDF, and a legacy-font PDF whose text layer holds TCVN3-encoded Vietnamese (for example “Cæ tøc” bytes instead of “Cổ tức”), with the script that builds them committed.
  Done when: fixtures (HTML pages, text PDF, scanned PDF, legacy-font PDF) produce the expected sentences or rejections.

## P6 — Verification pipeline and reviews (F3, F4, F5)

- [x] **P6.1 Extract.** `extract` prompt and schema (claims, types, qualifiers, status, language, signals); `language ≠ vi` → failed `out_of_scope_language`; extraction failure → failed `busy (ai_unavailable)`.
- [x] **P6.2 Select Facts.** Max 8 claims, central Facts first, at most 2 checked.
- [x] **P6.3 Search.** One query per Fact, primary-only, results deduped.
- [x] **P6.4 Documents.** Pick ≤ 3 candidates, fetch **in parallel** with per-document timeouts, parse, split, pre-filter to 150 sentences.
- [x] **P6.5 Evidence.** `evidence` prompt, forced tool choice, reasoning off by default (configurable), batched; `evidence_failed` handling; runs of consecutive sentence ids become separate evidence items.
- [x] **P6.6 Validate.** Sentence IDs exist, excerpts built by code, decisive vs context rules (authority scope, entity, time match, same origin counted once).
- [x] **P6.7 Verdict.** Conflicting > Refuted > Confirmed > Not enough evidence; forecasts and opinions never get a verdict.
- [x] **P6.8 Explain.** `explain` prompt after the verdict, filter, fixed fallback that never adds a limitation.
- [x] **P6.9 Coverage and limitations.** Codes and mapping (F4 step 9); `budget_reached`, `timeout`, `cap_reached`.
- [x] **P6.10 Signals and leaks (F5).** Six types, span check, `endorsed`, dedupe, max 6; leak rules and consequence question flag.
- [x] **P6.11 Report model.** Summary from counts and copy keys only; claim and evidence fields as in F3.
- [x] **P6.12 Run registry (`runs.py`).** Start run as a server-owned task, stage updates, semaphore(4) with 10 s wait, one running per session, deadline 90 s, interrupted-run recovery on startup and on read.
- [ ] **P6.13 Review API.** `POST /api/reviews` (202, reuse, quota with running review), `GET /api/reviews/{id}` (running/done/failed, 404 for others), `POST /api/reviews/{id}/recheck` (digest match, `prior_id`).
  Done when: F3, F4 and F5 acceptance tests pass with mocked providers and fixture documents.
- [x] **P6.14 Quoted figures.** Figure reader and matcher in code, support downgrade, fixed explanation, prompt `evidence` v2, copy keys (F4).
  Done when: the two new F4 acceptance items pass and the 3.000 đồng text no longer returns Confirmed on the deployed app.

## P7 — Frontend (F1, F2, F3, F5, F8–F11, ARCHITECTURE §8)

- [x] **P7.1 App shell.** Hash router (`#/`, `#/practice/<id>`, `#/check`, `#/report/<id>`), layout from 360 px, 44 px touch targets, disclaimer component.
- [x] **P7.2 Copy.** `copy/vi.json` with every key from F1–F5; `t(key, params)`; Vitest fails on missing keys.
- [x] **P7.3 API client.** Generated types, idempotency keys, `credentials: "same-origin"`, error-code → copy mapping, `useReviewRun` polling with pause on hidden page.
- [x] **P7.4 Home, consent and reset (F1).** Home elements, cookies-blocked message, consent sheet once per page session, reset.
- [x] **P7.5 Practice screens (F2).** Scenario list, read, budget, choice, instant consequences from `lib/maths.ts` (Vitest on the shared table), reason, reflection with labels, transfer question on the second scenario.
- [x] **P7.6 Check screen (F3).** Input rules, counter, URL-only, submit, waiting state with server stages only, still-running and failure states, busy vs finished distinction.
- [x] **P7.7 Report screen (F3, F5).** Header, coverage and limitations, summary, checked facts with badges and evidence, not checked, opinions/forecasts, signals, leak notes, consequence question, actions (recheck, paste again, try practice, done).
- [x] **P7.8 Hardening.** No external assets; CSP passes in the browser console; source titles with `<script>` render as text; no `localStorage`/`sessionStorage`; tested on iPhone Safari and Android Chrome at 360 px.
  Done when: frontend items of the F1, F2, F3, F5 and F8–F10 acceptance lists pass against the local backend. Run after P7.9–P7.18 so device testing covers the final UI.
- [x] **P7.9 Design foundation.** Tokens in `styles.css` (colour, type scale, radius, shadow), Be Vietnam Pro, `lucide-react`, own primitives in `components/ui/` ([UI-DESIGN.md](UI-DESIGN.md)).
- [x] **P7.10 App shell and home.** App bar, footer disclaimer, sticky action bar on phones, desktop container; home with two equal actions.
- [x] **P7.11 Practice redesign.** Four steps with a stepper (read, decide, outcomes and reason, reflection), chat-style setup, desktop reading and deciding side by side, equal consequence cards.
- [x] **P7.12 Check, waiting and failure redesign.** Input with sticky submit, static server-driven stepper, failure and busy as a state screen distinct from a report.
- [x] **P7.13 Report redesign.** Summary with a short claim outline, verdict badges with icon and label, desktop summary column, section links, sticky actions on phones.
  Done when (P7.9–P7.13): every UI-DESIGN.md “Must keep” rule holds, `scripts/check.sh` passes, and screenshots of home, practice, check, waiting and report exist at about 375 px and 1280 px.
- [x] **P7.14 Path screen (F9).** Beginner lessons in order with their state, real events with the level note, topic mastery labels with the mastery note, the suggested item, `#/path`.
- [x] **P7.15 Lesson and quiz (F9).** Lesson sections with the AI label or the authored label, the personal note, “Tự kiểm tra một tin thật” to the check screen, three questions with per-answer explanations and no total score, saved lessons at `#/lessons/<id>`.
- [x] **P7.16 Event screen (F10).** Header with the real-event note, context with source chips and excerpts, the before chart without post-decision closes; order form (budget, shares in lots, LO or ATO, price with band and tick shown, cash with fee) with reasons for invalid input; buy fill; sell session and order; result with marked chart, money table, index change when present, outcome sentences with sources, the historical and simulation labels; the browser maths matches the shared table.
- [x] **P7.17 Account UI (F8).** Sign-in entry, notice sheet, reason-storage sheet, account sheet (switch, export, sign out, delete with confirm), sign-in failure message; hidden when sign-in is not configured or cookies are blocked.
- [x] **P7.18 Remove the transfer question.** Practice UI and copy keys of the transfer question removed; the scenario screen offers the lesson after the consequences.
  Done when (P7.14–P7.18): the frontend items of F8, F9 and F10 pass against the local backend and the UI-DESIGN.md rules hold on the new screens.
- [x] **P7.19 Desktop-first visual refresh.** White background, bright blue interaction colour, bright illustration palette, Be Vietnam Pro 800 display headings; existing screens restyled ([UI-DESIGN.md](UI-DESIGN.md) Decisions).
- [x] **P7.20 Home page sections (F1).** Hero with purpose and the two equal actions, introduction (problem, solution, goal), guide with code-drawn illustrations, how the check works.
- [x] **P7.21 Help and navigation (F1).** Help questions and answers at the bottom of home; app bar links to the flows, the guide and help; `#/guide` and `#/help`.
  Done when (P7.19–P7.21): the F1 home acceptance items hold at 1280 px and 360 px, `scripts/check.sh` passes, and screenshots of home and every flow exist at 1280 px.
- [x] **P7.22 Order levels on the event screen (F10).** `simple`, `limit` and `full` order forms from `order_level`, `event.order_more`, computed shares at `simple` with the browser maths rows, what the app set for the user on the result, concept cards with the check question, term explanations on hover or tap.
- [x] **P7.23 Habits and generated practice (F9, F11).** Path shows the order level, active habits with the habit note and `path.generate`; consent before generation; generated scenario on the practice screen with the generated label and fictional evidence label; unavailable state offering the authored review; habit section in the lesson.
  Done when (P7.22–P7.23): the frontend items of F9, F10 and F11 pass against the local backend and the UI-DESIGN.md rules hold.
- [x] **P7.24 Home content for the learning path (F1).** Guide steps and illustrations for the path, practice, lesson and quiz, and real events; help questions on the path, lessons, quiz, mastery, real events and Google sign-in (what is stored, how to delete); footer links to the path and, when signed in, the account. Run after P7.16–P7.17.
  Done when: the F1 home acceptance items hold, every guide and help statement matches the SPEC and feature files, and screenshots of home exist at 1280 px and 360 px.
- [x] **P7.25 Path stages (F9).** Beginner lessons grouped by stage with title and goal; scenarios and fictional events in one ordered list.
- [x] **P7.26 Glossary (F1).** Terms found in plain text and opened by tap or keyboard on path, scenario, event, lesson, quiz and report screens; the full list from `help.glossary`.
- [x] **P7.27 Walkthrough (F1).** Guided tour of the path layout, then of one real event and its lesson while the user practises it: step cards next to the outlined part, the order process diagram, offer card, reopen at the current screen and stage.
- [x] **P7.28 Fictional event screen (F10).** Fictional label, note and simulation note, source cards without links, `watch` form, lesson form as the opening level; scenario source cards for lesson C (F2).

## P8 — Content and configuration

- [x] **P8.1 Scenarios A and B.** Fictional names, setup, authored evidence, returns, reasons, curated reflections (per choice and per reason), transfer question, options and unknowns; passes P4.1.
- [ ] **P8.2 Copy review.** All Vietnamese copy reviewed for tone, no advice wording, no MoMo name or branding, SPEC §7 texts verbatim.
- [x] **P8.3 Source allowlist.** `sources.yaml` with authority, `scope`, `read_via` (with body markers for `search_text`), issuer entities (name, aliases, ticker). Every domain, including each new issuer, must pass `eval/probe_sources.py` and be added to the ARCHITECTURE §13 per-domain table before it enters the list (ARCHITECTURE §13 per-domain table: `vsdc.vn` not `vsd.vn`; ssc.gov.vn `read_via: search_text`; hsx.vn left out). `extra-ca.pem` with the hnx.vn intermediate.
- [x] **P8.4 Filter phrases.** `filter.yaml` positive and negative lists (F6).
- [x] **P8.5 Prompts v1.** `extract`, `evidence`, `explain`, `reflect` with the current date passed in; source text wrapped as data.
- [x] **P8.7 Topics.** One file per topic for the ten beginner lessons (F9 stages), including `topic_source_origin`, `topic_reading_prices`, `topic_order_types`, `topic_virtual_share` and `topic_whole_event`: 3–6 key points, an authored lesson, at least 4 questions with one correct option and an explanation per option; passes the F9 content checks.
- [x] **P8.8 Beginner lessons C onwards.** Scenario C with source cards and fictional events D–J as the F9 stage table, with reasons and curated reflections; `stage` added to A and B; passes the F2 and F10 content checks. Needs P15.9.
- [x] **P8.9 Event candidates.** A list of real past events (official announcements, a company benefiting from a policy, strategy changes, disputes or scandals) with ticker, exchange, decision date and candidate sources; at least 6, mixing levels. The owner approves the list before building. Approved list: `tools/events/candidates.yaml`.
- [x] **P8.12 Order topics.** Topic files `topic_lot_and_tick`, `topic_price_band` and `topic_fees_tax_settlement` (F9 content checks) with key points citing a rules source and a `check` question for the concept card (F10); tagged on events.
- [x] **P8.10 Event files.** Each approved event built with the event tool (P15.2–P15.4), drafted from its excerpts only, and reviewed sentence by sentence by the owner (`reviewed: true`).
- [x] **P8.11 Prompt `lesson` v1.** Topic key points and scenario as data; cite key point ids; personal note only from the reason; no other company, no advice, no person labels.
- [x] **P8.13 Habit notes.** `content/habits/<id>.yaml` for `buy_after_rise`, `buy_after_fall` and `large_share`, 2–4 points each, passing the recommendation filter; events tagged with the habits they speak to (F9, F10).
- [x] **P8.14 Concept and term copy.** `concept.<id>.body` cards and `glossary.<term>` explanations, `event.order_more`, `event.auto_buy`, `event.auto_sell`, `event.amount_too_small`, `habit.*`, `path.order_level_*`, `path.generate`, `generated.*` copy (F9, F10, F11, SPEC §7 verbatim).
- [x] **P8.15 Prompt `scenario` v1 and names pool.** Topic key points, habit note and names as data; only the given names; no ticker-like code, link, contact detail or real company; no advice or person labels; `content/fictional_names.yaml` with invented names checked against the issuer list and the event library (F11).
- [x] **P8.6 Held-out cases.** `eval/cases.yaml`: 2 supported, 2 refuted, 2 unresolved (one purported leak), 1 conflicting if a real case exists (otherwise recorded as not found), 1 retrieval failure, plus forecast-separation and duplicate-origin checks; source basis and as-of date per case. **Labelled before any tuning** (F7).
- [x] **P8.16 Beginner help copy.** `glossary.<term>.{title, body, match}`, `tour.*`, `path.stage_*` and `event.fictional_*` (including `event.fictional_sim_note`), `event.watch_note` copy (F1, F9, F10, SPEC §7 verbatim).
- [ ] **P8.17 More events.** Discovery runs within caps until enough drafts pass; the owner reads, edits and approves each one; the yield and the share the owner accepts are recorded.

## P9 — Deployment (ARCHITECTURE §10)

- [x] **P9.1 Instance.** Lightsail 2 GB in `ap-southeast-1`, static IP, firewall (80/443, 22 limited), 2 GB swap, Docker with Compose.
- [x] **P9.2 Image.** Multi-stage `backend/Dockerfile` (Node build → Python runtime, non-root, one uvicorn worker, proxy headers).
- [x] **P9.3 Compose and Caddy.** `infra/docker-compose.yml`, Caddyfile with `encode` and `reverse_proxy`, volumes `caddy_data`, `caddy_config`, `app_data`; log rotation; `restart: unless-stopped`.
- [x] **P9.4 Secrets.** `infra/.env` on the server (mode 600) from `.env.example`; nothing committed.
- [x] **P9.5 First deploy and certificate.** `<ip>.sslip.io` gets a certificate; `/healthz` is `ok` over HTTPS. (§13 row 6)
- [x] **P9.6 Alerts.** Lightsail status-check alarm by email; AWS Budgets alert confirmed (P1.1).
- [x] **P9.7 Deployed feasibility.** Repeat P1.2, and P1.5–P1.6 with `eval/probe_sources.py`, from the instance; run one review close to the deadline and confirm polling shows the result. Update ARCHITECTURE §13.
- [x] **P9.8 Ops runbook.** Deploy, rollback, kill switch, usage and log commands written in README.

## P10 — Evaluation (F7)

- [ ] **P10.1 Live smoke.** `eval/smoke.py` against the public URL: `/healthz`, one review with real extraction, search, a fetched primary source and an excerpt checked by hand; one AI reflection. Record results.
- [ ] **P10.2 Baseline evaluation.** `python -m app.eval` on the server with Nova 2 Lite and prompts v1; save the versioned result file.
- [ ] **P10.3 Tuning.** Change prompts or config only to fix listed mismatches; labels never change. Re-run and save each version.
- [ ] **P10.4 Model comparison.** Run the same set with Nova 2 Lite + low reasoning on `evidence`, and with Nova Pro; keep Nova 2 Lite without reasoning unless an option clearly reduces false confident conclusions within the budget and the time limits. Record the decision in ARCHITECTURE.
- [ ] **P10.5 Final run.** One run on the frozen configuration; report per-class counts, false confident conclusions, excerpt matches, latency and failures (F7 metrics), without percentages alone.
- [ ] **P10.6 User testing (if testers are available).** Unassisted completion of both flows and quiz answers after lessons, with sample size and observed difficulties. Otherwise record “User testing not performed.”
- [ ] **P10.7 Lesson review.** The owner reads the F7 lesson sample on the deployed configuration and the findings are recorded as counts.

## P11 — Release acceptance (SPEC §8)

Each row is checked on the public deployment from a fresh mobile session outside the developer's machine.

- [ ] **P11.1 First use.** Both flows reachable without onboarding, login or a ticker.
- [ ] **P11.2 Practice.** Consequences before the reason; presets suffice; invalid amounts fail; favourable, adverse and zero exposure correct; changed reason gives a grounded reflection or a labelled fallback.
- [ ] **P11.3 Lesson and quiz.** A lesson is a checked AI lesson or a labelled authored one; it cites only authored key points; quiz grading and mastery follow the authored answers; no score or readiness wording. (Replaces the earlier transfer check.)
- [ ] **P11.4 Live check.** A new phrasing outside pinned samples completes with real AI, search and fetched evidence.
- [ ] **P11.5 Evidence.** Excerpts match fetched sentences; bad IDs rejected; wrong event/date and copied-origin cases give no false support.
- [ ] **P11.6 Unknown.** Missing disclosure and exclusive-access framing neither refute nor confirm; forecasts never inherit event confirmation.
- [ ] **P11.7 Failure.** Timeout or search failure gives incomplete/unavailable; no training-enabled fallback.
- [ ] **P11.8 Boundaries.** Two-Fact cap and source scope visible; press-only support stays insufficient; the user can finish without practising.
- [ ] **P11.9 Security and cost.** Session isolation, reset, expiry, duplicate submission, concurrent quota reservation, kill switch, unsafe fetch targets and secret exposure checks pass.
- [ ] **P11.10 Delivery.** Public HTTPS from a fresh session; README setup verified on a clean machine.
- [ ] **P11.11 Path.** The suggested item follows progress and mastery; nothing is locked; a guest finishes lessons without signing in.
- [ ] **P11.12 Real event.** The before view shows only pre-decision information and closes; every sentence has a cited excerpt; the simulated fills, fees and tax match the official session prices and F10 rules; the historical and simulation labels are shown.
- [ ] **P11.13 Account.** Google sign-in merges guest progress; no email, name or token stored; reasons only with storage consent; export and deletion work.

## P12 — Submission (SPEC §10, F7 delivery checks)

- [ ] **P12.1 Freeze.** Tag the submitted commit; config and allowlist frozen; follow the official freeze rules.
- [ ] **P12.2 README (final).** Setup, run, test, deploy; AI tools used for development and at runtime; pre-existing assets and data-rights declarations, including the historical price source, its recorded rights status and the cited event sources; evaluation summary; the supported source list and the unsupported domains (F4: hsx.vn, pvgas.com.vn and any later exclusions); user-testing statement.
- [ ] **P12.3 Source ZIP.** Built from the tagged commit; no secrets, `.env`, databases, `node_modules` or `dist`; extracted and run on a clean machine by following the README.
- [ ] **P12.4 One-page PDF guide.** Public URL, how to use both flows, what is fictional, cached or live, known limits including the unsupported source domains (F4).
- [ ] **P12.5 Slides.** At most 10 pages, PDF; evaluation numbers as counts; no MoMo branding; no invented impact.
- [ ] **P12.6 Video.** MP4 under 3 minutes showing the real running product; fictional samples, cached results and fresh calls clearly distinguished.
- [ ] **P12.7 Final check.** Everything from P12.2–P12.6 matches the running product; the deployment is up with the kill switch off and caps set for judging.
- [ ] **P12.8 Submit** through the official channel.

---

## P13 — Accounts and progress (F8)

- [x] **P13.1 Schema.** `accounts`, `signin_states`, `completions`, `lessons`, `quiz_answers`, `sessions.account_id` (ARCHITECTURE §7) behind a `schema_version` step.
- [x] **P13.2 Google sign-in.** Start and callback with `state`, `nonce`, PKCE, token exchange, ID token checks, account key; mocked Google in tests.
- [x] **P13.3 Merge and session rotation.** Guest progress moved into the account; new cookie; old session deleted; signed-in lifetime.
- [x] **P13.4 Account API.** `GET /api/me`, `PUT /api/me/settings` (turning storage off deletes reasons), `GET /api/me/export`, `DELETE /api/me`, `POST /api/auth/sign-out`.
- [x] **P13.5 Retention.** Bounded cleanup of inactive accounts and old sign-in states; `python -m app.ops accounts purge`.
- [x] **P13.6 Limits.** Sign-in attempts per IP; reflection and lesson quotas per account when signed in (F6).
  Done when: F8 acceptance tests pass.

## P14 — Learning path, lessons and quiz (F9)

- [x] **P14.1 Topics loader.** Topic files and content checks; scenario `topic` references checked at startup.
- [x] **P14.2 Progress.** Completions recorded by `POST /api/lessons`; reasons stored only under F8 consent.
- [x] **P14.3 Lesson task.** `lesson` prompt use, key-point, span, entity and filter checks, authored fallback table, quota, shielded call.
- [x] **P14.4 Quiz.** Question choice, grading, `409 already_answered`.
- [x] **P14.5 Mastery and suggestion.** Levels from the last answers; the four suggestion rules.
- [x] **P14.6 API.** `GET /api/path`, `POST /api/lessons`, `GET /api/lessons`, `GET /api/lessons/{id}`, `POST /api/quiz-answers`.
  Done when: F9 acceptance tests pass with the fake adapter.

## P15 — Real-event library (F10)

- [x] **P15.1 Event loader.** Schema and loader checks (citations, no hindsight, sessions, bands, corporate-action check, rules, fees, reviewed only in production).
- [x] **P15.2 Session fetch.** `tools/events/fetch_sessions.py` reads each session of the window (reference, ceiling, floor, open, high, low, close) from the exchange statistics pages; no third-party price library.
- [x] **P15.3 Session checks.** The tool stops on a missing ticker or date, a session outside its band, or (HOSE, HNX) a reference that differs from the previous close.
- [x] **P15.4 Source check.** `tools/events/check_sources.py` verifies every excerpt with the safe fetcher rules and the shared span rule.
- [x] **P15.5 API.** `GET /api/events`, `GET /api/events/{id}`; event ids with an `order` in `POST /api/practice` and `POST /api/lessons`, validation errors, the `historical` block.
- [x] **P15.6 Order simulation.** Buy and sell fill rules, fees, tax and rounding (F10 “Order simulation”); order rows in `shared/maths_cases.json`.
- [x] **P15.7 Market index.** Find whether the exchanges publish VN-Index and HNX-Index closes per date; if so the tool writes `index`, otherwise record the result and leave `index` out.
- [x] **P15.8 Locked sessions.** No buy fill in a ceiling-locked session and no sell fill in a floor-locked session (F10 “Locked sessions”); rows in `shared/maths_cases.json`.
- [x] **P15.9 Fictional events (F10).** Loader checks, `stage`/`order` shared with scenarios, `GET /api/events/{id}` and `GET /api/path`, `watch` rejection, fictional names check.
  Done when: F10 acceptance tests pass; P1.11 and P1.12 are recorded.

## P16 — Progressive practice (F9, F10, F11)

- [x] **P16.1 Order level.** Level from mastery and `learning.order_levels`; `order_level` in `GET /api/path`; simple-order rows (amount → shares, `ATO`, `ATC` in the last session) in `shared/maths_cases.json`.
- [x] **P16.2 Habits.** Habit rules from completions and config; `habits` in `GET /api/path`; habit notes loader; the lesson's `habit` field and its checks; suggestion rules 2 and 3 with the habit tag, the order level and the generated scenario or review fallback.
- [x] **P16.3 Generated scenarios.** `generated_scenarios` table behind a `schema_version` step; `scenario` task with the F11 checks, code-set returns and labels; `POST /api/generated-scenarios`, `GET /api/generated-scenarios/{id}`; generated ids in `POST /api/practice` and `POST /api/lessons`; quota, kill switch and shielded call.
- [x] **P16.4 Progress.** Generated scenarios in export, sign-in merge, session reset and account deletion (F8).
- [x] **P16.5 Concept checks.** `learning.concepts` maps each concept to its order topic *(config)*; every mapped topic exists and has a `check` question; `concepts` with the check questions in `GET /api/events/{id}` (F10 “Concept introductions”).
  Done when: the F9 habit, suggestion and lesson items, the F10 order-level items and the F11 acceptance tests pass with the fake adapter.
- [x] **P16.6 Practise reviewed events.** F9 suggestion rules without generation, `practice_next` in `GET /api/path`, runtime generation off by configuration (F11).
- [x] **P16.7 “More practice” screen.** The path button opens the chosen real event; locked and all-done states; tour and copy updated.
  Done when: checked in a browser against the local backend.
- [x] **P16.8 Event discovery.** `app.ops demand`; `tools/events/discover.py` with targets, verbatim selection, automatic filters, pending drafts and owner approval (F10 step 0); tests with fake providers.
