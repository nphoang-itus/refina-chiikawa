# AGENTS.md

Instructions for any coding agent (Claude Code, Codex, others) working in this repository. Claude Code (v2.1.277 or later) reads this file directly, so keep all instructions here and do not add a `CLAUDE.md` or `CLAUDE.local.md`: either one makes Claude Code skip this file.

**FinMirror** is an AI assistant for young first-time investors in Vietnam, built for MoMo Tech Contest 2026. It verifies rumors, investment invitations and facts about a stock, checks the reasons behind a simulated order (Decision Mirror), and teaches from the mistakes it finds. The specs and a clickable prototype are done; the real product is being built step by step from the checklist.

## 1. Read before you code

| Document | What it owns |
| --- | --- |
| [`docs/SPEC-en.md`](docs/SPEC-en.md) | Scope, shared contracts, cross-cutting rules, acceptance bar. **Canonical** |
| [`docs/features/`](docs/features/) | One file per feature (M1–M9, S1, S2): flows, schemas, edge cases, acceptance tests |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Stack, repo layout, pipeline internals, providers, data model, API, operations |
| [`docs/CHECKLIST.md`](docs/CHECKLIST.md) | Ordered build steps with IDs (`6.3`, `10.7`…) and exit checks per phase |
| [`docs/SPEC-vi.md`](docs/SPEC-vi.md) | Vietnamese translation of SPEC-en, kept in sync |
| [`prototype/`](prototype/) | Clickable reference for screens, copy and flows. **Not production code**; do not import from it |

When documents disagree: SPEC-en wins over a feature file, a feature file wins over ARCHITECTURE for feature behaviour, ARCHITECTURE wins for technical structure. If the conflict matters to your task, stop and ask instead of picking one.

## 2. How to take and finish a task

1. Pull `main`. Take the item you were assigned, or the next unchecked item in `docs/CHECKLIST.md` whose dependencies are done (see the dependency table at the top of the checklist).
2. Read the linked spec sections in full: the feature file, the SPEC sections it cites, and the ARCHITECTURE section for the module.
3. Implement only that item. Do not build ahead, do not add features, settings or screens the specs do not ask for. Deferred items (S1, S2, D1, a desktop layout) are not built until the owner says otherwise.
4. Write tests with the code. Every rule in `rules/`, `guardrails/` and the verification steps needs unit tests; the feature file's **Acceptance tests** list is the bar.
5. Tick the checkbox in `docs/CHECKLIST.md` in the same change.
6. If the spec turns out to be wrong or incomplete, do not silently diverge. Ask the owner, then update the docs in the same change: SPEC-en first, then SPEC-vi, the feature file, ARCHITECTURE and CHECKLIST as needed.
7. Report back to the owner in **Vietnamese**: what was done, how it was tested, anything left open.

## 3. Product rules that must never break

These come from SPEC §4–§6 and are the reasons the product is trustworthy. Breaking one is a bug even if tests pass.

- **Code decides, the LLM reads.** Verdicts, hold rules, bias catalog order, source tiers, fraud levels and key-facts status are computed in code (`rules/`, `guardrails/`). The LLM only extracts claims, points to sentence ids, classifies stance and writes explanations.
- **Excerpts are verbatim by construction.** The LLM returns sentence ids; code builds the excerpt from the fetched page text. Never display LLM-written text as a quote.
- **Tiers come from config** (`config/sources.yaml`, plus the company website from `content/tickers.csv`). Tier 3 never counts as evidence. Articles quoting one origin count as one source.
- **No investment advice.** No buy/sell recommendation or price target anywhere in LLM output or UI copy. All user-facing LLM text passes `guardrails/recommendation_filter.py`. Forbidden as labels or verdicts: "được duyệt", "chấp thuận", "tốt", "an toàn", "nên mua", "nên bán", "khuyến nghị", "giá mục tiêu". The post-check label is exactly "Lý do đã được kiểm tra nguồn".
- **Fixed Vietnamese copy.** Every UI string lives in `frontend/src/copy/vi.json`; verdict names, labels and notes come from the copy file (SPEC §5.7), never from the LLM. No hard-coded UI text in components.
- **Data sensitivity routing.** Runs from pasted text (M1), orders (M4) and questions (S2) are *user text* and may only use pools with `trains_on_input: false`. Ticker profiles (M2) and the benchmark are *public*.
- **Credits only, never real money.** LLM and search calls go through the pool and provider routers with hard caps. Never add a paid API, a billing method or a provider that charges real money without the owner's approval. Health checks never spend LLM or search credit.
- **One path to external services.** Only the backend AI modules (`providers/`, `verification/`) call LLMs, search or fetchers, and always through the caches (claim, search, LLM response).
- **Repeatability.** Use provider-enforced JSON schemas where supported. Otherwise, require a tool call and validate its arguments with Pydantic. Retry an invalid fallback output once if data and credit limits permit, then try the next eligible candidate if it still fails. Use and cache only validated output. Do not pass `temperature` or other sampling parameters. Prompts are versioned files in `prompts/`, and the version is part of every cache key.
- **Fictional samples.** Sample rumors and invitations use invented companies, tickers and `.example`-style names, labelled "TIN ĐỒN MÔ PHỎNG". Never invent rumors about real companies. The only exception is the M9 benchmark, whose test claims stay internal.
- **Store little.** Keep only short excerpts, links and publish dates, never full articles.
- **No MoMo branding.** The visual style may resemble an e-wallet, but never use MoMo's name, logo or brand assets in the product.

## 4. Stack and layout

Full detail in [ARCHITECTURE §2 and §5](docs/ARCHITECTURE.md#2-technology-decisions).

| Part | Choice |
| --- | --- |
| Backend | FastAPI, Python 3.12, async SQLAlchemy 2 + Alembic, PostgreSQL 16, one uvicorn worker, APScheduler worker |
| Frontend | Next.js App Router, TypeScript, Tailwind, shadcn/ui, TanStack Query, static export, **mobile-first from 360 px** |
| AI | Plain `asyncio` pipeline; `LLMProvider`, `SearchProvider`, fetchers and `PriceProvider` behind adapters |
| Infra | Docker Compose on Lightsail, Caddy, Amplify for the frontend |

```text
frontend/          Next.js app; src/copy/vi.json holds all UI strings
backend/app/       api, auth, verification, rules, guardrails, providers, simulator, learning, journey, admin, db
backend/config/    sources, models, pools, providers, rules, universe (YAML)
backend/content/   tickers, ticker questions, fraud lexicon, lessons, level check, challenges
backend/prompts/   versioned prompt templates
benchmark/         M9 claims, runner, results
infra/             docker-compose, Caddyfile, deploy and backup scripts
```

## 5. Coding conventions

- **Config over constants.** Thresholds, TTLs, limits and windows live in `config/rules.yaml`; domains in `sources.yaml`; content in `content/`. No magic numbers in code.
- **Typed boundaries.** Pydantic models for API bodies and LLM outputs; validate LLM output against the schema, then apply the code checks from the feature file (sentence range, substring checks, catalog membership).
- **Tests do not hit the network.** Mock LLM, search, fetch and price providers in unit and integration tests. Live checks (real search, real pages) are separate, opt-in tests and must not spend production credit.
- **Frontend:** mobile-first layouts tested at 360 px; show live progress from SSE; reconnect with `Last-Event-ID` (including on `visibilitychange`).
- **Secrets** never enter the repo. Use `.env` locally and keep `.env.example` up to date.
- Code, comments, commit messages and docs are in **English**. UI text is Vietnamese, from the copy file only.
- **Tooling.** Backend: `uv` with `pyproject.toml`, `ruff` for format and lint, `mypy` for types, `pytest` for tests. Frontend: `pnpm`, ESLint and Prettier, Vitest. Do not add another formatter, linter or package manager.

## 6. Commands

Phase 3 of the checklist sets up tooling. Each of `3.2`–`3.7` names the row it fills; the item is not done until its row holds the exact, tested command. Until then, look for the command in the tool's config (`pyproject.toml`, `package.json`, `infra/`) and do not invent one.

| Task | Command |
| --- | --- |
| Run backend locally | _to be added (3.5)_ |
| Backend tests | _to be added (3.3)_ |
| Backend lint and type-check | _to be added (3.7)_ |
| Run frontend locally | _to be added (3.6)_ |
| Frontend lint, type-check, tests | _to be added (3.7)_ |
| Database migration | _to be added (3.4)_ |
| Benchmark run | `python -m benchmark.run [--fresh]` (M9) |

Run the relevant tests and linters before saying a task is done, and report the actual results.

## 7. Docs conventions

- `SPEC-en.md` is canonical; every change to it is mirrored in `SPEC-vi.md` in the same change.
- No dates, deadlines, milestones or day plans in SPEC, feature files or ARCHITECTURE. Phrase time-dependent requirements without dates (for example "through judging").
- Keep docs plain and concrete: tables for rules, short sentences, no marketing language.
- Pitch material (slides, video script, judge Q&A) is not part of `docs/`.

## 8. Git and working alongside other agents

- **`main` must always run.** Work happens on one branch per checklist phase, named `phase/<n>-<slug>`, for example `phase/6-verification`. Each checklist item is one commit on that branch, with the item ID at the start of the subject, for example `6.3: decompose task with license claims`. Use `fix/…` for a bug fix found on `main`. Docs-only changes may go straight to `main`.
- Branch from the latest `main`. Merge the phase branch into `main` when the phase's exit check passes, or earlier when the owner asks. Before merging, rebase on `main` and run the tests and linters (CI once `3.7` exists); merge only when they pass. Merge without squashing, so `main` keeps one commit per item, then delete the branch.
- Commit, push and merge only when the owner asks.
- Never force-push to `main` or rewrite its history. Do not delete unmerged branches unless the owner asks.
- Several agents may work in parallel. Give each agent its own git worktree and branch (`git worktree add ../momo-<slug> -b phase/<n>-<slug>-<agent>`), so agents never share a working directory, and merge their branches into the phase branch. Stay inside the files your item needs. For shared files (`vi.json`, `config/*.yaml`, Alembic migrations, `CHECKLIST.md`), pull right before editing, keep the edit minimal, and add a new migration instead of editing an existing one.
- If you find unrelated problems, report them to the owner instead of fixing them in the same change.
