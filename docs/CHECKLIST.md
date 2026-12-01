# FinMirror – Build checklist

The full list of work needed to take FinMirror from empty repo to a submitted, judge-ready product. Work through it top to bottom. Each phase ends with an **exit check**; do not start a later phase that depends on it until the exit check passes. Phases marked *parallel* can run alongside others.

What to build is defined in [SPEC-en.md](SPEC-en.md), [ARCHITECTURE.md](ARCHITECTURE.md) and [features/](features/). This file only orders the work and links to those docs. When a doc changes, update the matching items here.

**How to use:** tick an item when it is merged to `main` and its test passes. Reference the item ID (for example `6.4`) in the commit or PR title.

| Phase | Topic | Depends on |
| --- | --- | --- |
| 0 | Accounts, credits and decisions | – |
| 1 | Feasibility spikes | 0 for credentials and credits used by live API tests |
| 2 | Content and config (*parallel*) | 1 for domains |
| 3 | Repo and infrastructure skeleton | 0 |
| 4 | Auth, consent and accounts | 3 |
| 5 | Provider adapters | 3, 1 |
| 6 | Verification pipeline and M1 | 4, 5 |
| 7 | M3 fraud signals | 6 |
| 8 | M2 ticker profile | 6 |
| 9 | M6 level | 6 |
| 10 | M4 simulated trading and Decision Mirror | 6, 8 |
| 11 | M5 catch-up lessons | 10 |
| 12 | M7 journey | 10, 11 |
| 13 | M8 judge-ready setup | 7–12 |
| 14 | M9 accuracy benchmark | 6 (start early), 8 |
| 15 | Quality pass and user tests | 13 |
| 16 | Deliverables | 14, 15 |
| 17 | Submission, freeze and judging | 16 |
| – | Deferred: S1, S2, D1 | every Must passes |

---

## Phase 0 – Accounts, credits and decisions

- [x] **0.1** Assign team roles and owners for each phase (SPEC §9).
- [x] **0.2** Decide which AWS account is **A (production)** and which is **B (development and benchmark)** ([ARCHITECTURE §4](ARCHITECTURE.md#4-deployment)). Apply the credits to each and note the balances. Account A now; B when it is usable (until then A also runs development and the benchmark).
- [x] **0.3** Set up AWS Budgets: alert emails at 50% and 80%, plus a budget action that blocks Bedrock when the limit is hit. Account A now; B when it is usable.
- [x] **0.4** Enable Bedrock model access (Amazon Nova, Claude Sonnet 5.5, Claude Haiku 5.5) in `ap-southeast-1`. Account A now (Nova works; Claude is not available, see 0.6); B when it is usable.
- [ ] **0.5** **Nova credit check:** make one test call per account. After billing updates, confirm in Cost Explorer that credits cover it. Record the result in ARCHITECTURE §15.
- [x] **0.6** **Claude credit check:** make one test call through the global profile (`global.anthropic.claude-haiku-5-5`). Confirm whether the Marketplace charge is covered by credits. If it is not, Claude pools stay `enabled: false`. Record the result.
- [x] **0.7** Create a Google AI Studio key for Gemini (public data only, `trains_on_input: true`).
- [x] **0.8** List any other LLM credit sources the team can get, with amounts and data-training terms.
- [x] **0.9** Create two Tavily accounts or keys: production and development.
- [ ] **0.10** **Price source:** email vnstock (support@vnstocks.com) or a broker asking for written confirmation for a non-commercial contest demo. Pick the upstream source and key. Record the reply in ARCHITECTURE §15.
- [x] **0.11** Choose the API hostname: team domain or `sslip.io`.
- [x] **0.12** Verify the fictional sample names "Công ty CP Năng lượng Lục Vân" (`ZLV`) and "Quỹ Đầu tư Kim Tín Phát" match no real listed company, fund or brand. Replace them if they do ([M8](features/M8-judge-setup.md#sample-inputs)).
- [x] **0.13** Set up the coding agents (Claude Code, Codex, Kiro) and agree on coding conventions: formatter, linter, branch naming, PR review. Recorded in AGENTS.md §5 and §8.

**Exit check:** at least one LLM pool is confirmed credit-covered and handles Vietnamese; both Tavily keys work; budgets and alerts are active.

## Phase 1 – Feasibility spikes

These are throwaway scripts in `spikes/`. Keep the findings and delete the code.

- [x] **1.1** Fetch the main pages and one disclosure page from hsx.vn, hnx.vn, ssc.gov.vn, congbothongtin.ssc.gov.vn and the 2 largest press sites with `httpx` + `trafilatura`. Note which need Playwright; that list becomes `browser_allowlist`.
- [x] **1.2** Extract text and dates from 3 real disclosure PDFs with `pypdf`. Note any scanned PDFs.
- [x] **1.3** Run 10 Vietnamese queries on Tavily with and without `include_domains`. Check hit quality and how many hits are tier 1–2.
- [x] **1.4** Test the configured evidence models on a public Vietnamese page. Record native schema support, fallback behavior and output quality.
- [x] **1.5** Prototype the sentence splitter on 10 real pages, including numbers ("1.000.000đ", "30%."), "TP.HCM" and bullet lists.
- [ ] **1.6** Fetch end-of-day prices for 3 tickers from the chosen price source. Blocked on 0.10 and deferred until before real prices are enabled for the Phase 10 simulator.

**Exit check:** 1.1–1.5 have written results in ARCHITECTURE §15, with any required spec updates. The open 1.6 result is recorded there and does not block Phase 1.

## Phase 2 – Content and config (*parallel*)

Content is written by the team, in Vietnamese where it is shown to users.

- [x] **2.1** `config/sources.yaml`: tier-1 and tier-2 domains, a blocked list and `browser_allowlist` (SPEC §4.4, from 1.1).
- [x] **2.2** `content/tickers.csv`: ticker, exchange, company_name, website for all HOSE/HNX/UPCoM tickers, from public listings.
- [x] **2.3** `config/universe.yaml`: about 20 liquid tickers, each with a base price for the simulated fallback.
- [x] **2.4** `content/ticker_questions.yaml`: 5 questions with query templates and staleness windows ([M2](features/M2-ticker-profile.md#standard-question-set)).
- [x] **2.5** `content/fraud_signals.yaml`: strong and weak patterns, labels and advice ([M3](features/M3-fraud-signals.md#signal-catalog)).
- [x] **2.6** Recommendation filter phrase list, a positive test set and a negative test set ("mua lại cổ phiếu quỹ", "mua ròng", "bán ra") ([ARCHITECTURE §13](ARCHITECTURE.md#13-guardrails-and-security)).
- [x] **2.7** `content/lessons/*.yaml`: 6 lessons, each with 3 quiz questions ([M5](features/M5-catch-up-lessons.md#lesson-catalog)).
- [x] **2.8** `content/level_check.yaml`: 5 questions ([M6](features/M6-level-check.md#quiz)).
- [x] **2.9** `content/challenges.yaml`: one or more challenge questions per hold reason and bias ([M4](features/M4-decision-mirror.md#mirror-logic)).
- [ ] **2.10** `frontend/src/copy/vi.json`: every UI string, including the fixed strings and forbidden words in SPEC §5.7.
- [x] **2.11** Consent screen text: which data goes to which providers, data processed outside Vietnam, what is stored (SPEC §5.4).
- [x] **2.12** `config/rules.yaml`: verdict thresholds, staleness, similarity threshold, cache TTLs, run limits, rate limits, `max_position_pct`.
- [x] **2.13** `config/pools.yaml`, `config/models.yaml`, `config/providers.yaml` from the Phase 0 results. Set `hard_cap_usd` to at most 70% of each real balance.

**Exit check:** all files load and pass schema validation, and the startup check that every bias and hold reason maps to a lesson passes.

## Phase 3 – Repo and infrastructure skeleton

- [x] **3.1** Repo layout as in [ARCHITECTURE §5](ARCHITECTURE.md#5-repository-layout), with a root README stub.
- [ ] **3.2** Backend skeleton: FastAPI app, settings from env, structured JSON logs with run ids, `/healthz` (DB and config only). Fill the "Run backend locally" row in AGENTS.md §6.
- [ ] **3.3** Backend test setup: pytest with a Postgres test database and fixtures. Fill the "Backend tests" row in AGENTS.md §6.
- [ ] **3.4** SQLAlchemy models and the first Alembic migration for every table in [ARCHITECTURE §10](ARCHITECTURE.md#10-data-model), including the supporting tables. Fill the "Database migration" row in AGENTS.md §6.
- [ ] **3.5** `infra/docker-compose.yml` (caddy, api, worker, postgres), a shared Dockerfile for api and worker, and a local `.env.example`. Update the "Run backend locally" row in AGENTS.md §6 to the Compose command.
- [ ] **3.6** Frontend skeleton: Next.js static export, Tailwind, shadcn/ui, TanStack Query, `vi.json` loader, an API client with the bearer token, and a mobile-first layout from 360 px. Fill the "Run frontend locally" row in AGENTS.md §6.
- [ ] **3.7** CI (GitHub Actions): lint, type-check and tests for backend and frontend on every push. Fill both lint and test rows in AGENTS.md §6.
- [ ] **3.8** Lightsail 4 GB instance in `ap-southeast-1`, static IP, firewall open only on 22/80/443, Docker installed.
- [ ] **3.9** Secrets in SSM Parameter Store, and a deploy script that writes `.env` (mode 600) and runs `docker compose pull && up -d`.
- [ ] **3.10** Caddy with TLS on the chosen hostname; SSE passes through without buffering.
- [ ] **3.11** Amplify app connected to the repo (deploy on push to `main`). API CORS allows only the Amplify domain.
- [ ] **3.12** S3 backup bucket and a daily `pg_dump` job; take a Lightsail snapshot before each deploy.

**Exit check:** a push to `main` deploys the frontend, and the deploy script ships the API. The live frontend calls the live `/healthz` over HTTPS.

## Phase 4 – Auth, consent and accounts

- [ ] **4.1** User model with roles `user`/`judge`/`tester`/`demo`/`admin`, argon2 hashing, and `username`.
- [ ] **4.2** `POST /auth/login` (email or username), 7-day bearer token, `POST /auth/logout`, `GET /me`.
- [ ] **4.3** `POST /consent`; endpoints that need consent reject without it; declining consent logs the user out.
- [ ] **4.4** `scripts/seed_accounts.py` creates judge1–5, tester1–8, demo and admin accounts with readable passphrases ([M8](features/M8-judge-setup.md#accounts)).
- [ ] **4.5** Rate limiter: per-account limits on verifications and orders; per-IP limit on login only; `429` returns the rate-limit message.
- [ ] **4.6** Frontend: login, consent and auth guard pages; first-run flow login → consent → level quiz (placeholder) → home.

**Exit check:** a seeded judge can log in on the live site and reach an empty home page.

## Phase 5 – Provider adapters

- [ ] **5.1** The `LLMProvider` interface and `LLMResult` ([ARCHITECTURE §7.1](ARCHITECTURE.md#71-llmprovider-and-credit-pools)).
- [ ] **5.2** `BedrockNovaProvider` (Converse forced tool call with the task schema and Pydantic validation of the tool arguments).
- [ ] **5.3** `BedrockClaudeProvider` (`AnthropicBedrockMantle`, structured outputs); used only if 0.6 passed.
- [ ] **5.4** `GeminiProvider` (response schema).
- [ ] **5.5** Pool router:
  - try candidates in order, skipping those that are disabled, over their cap, or not allowed for the data sensitivity;
  - retry an invalid forced-tool payload once with the same candidate if it remains eligible and under cap, then fall through if it still fails. Other provider errors and invalid native structured outputs fall through immediately;
  - raise `NoCreditAvailable` when no candidate is left.
- [ ] **5.6** `llm_calls` accounting with a price table, pool spend and hard-cap enforcement.
- [ ] **5.7** LLM response cache.
- [ ] **5.8** Router unit tests: user-text runs never reach a `trains_on_input` pool; caps apply to every attempt; invalid tool payloads retry at most once; fallthrough order holds; invalid output never enters the cache.
- [ ] **5.9** `SearchProvider` and `TavilyProvider` (`include_domains`, basic search).
- [ ] **5.10** Search cache and `provider_usage` monthly counters; search router (Tavily first, AgentCore second, otherwise empty results).
- [ ] **5.11** `AgentCoreWebSearch` adapter. Build it when Tavily quota runs short, after a short spike on its API.
- [ ] **5.12** `HttpFetcher` (timeout, size limit, per-domain rate limit, `trafilatura` + `htmldate`). Test that an implausible extracted publication date is rejected. Check HNX TLS and the SSC disclosure portal from the deployment image.
- [ ] **5.13** `PdfFetcher` (`pypdf`, ≤ 5 MB, skips scanned PDFs). Test missing dates and conflicting posting dates and PDF file timestamps. Document how unreadable portions of a text layer are excluded from excerpts.
- [ ] **5.14** `BrowserFetcher` (Playwright, allowlist only, at most 2 pages at once, plus the tier-1 short-text retry).
- [ ] **5.15** Shared sentence splitter with unit tests for numbers, abbreviations, line breaks, lists and verbatim offsets ([ARCHITECTURE §6.4](ARCHITECTURE.md#64-evidence-validation-code)).
- [ ] **5.16** `PriceProvider`: EOD source → last stored close → simulated price; daily worker job; `prices` table; labels. Use simulated prices to verify this phase while 0.10 and 1.6 are pending.
- [ ] **5.17** The `ops_settings` table with env overrides: `ai_enabled`, `search_enabled`, `price_source`, `alerts_enabled`, limits, per-pool `enabled`.

**Exit check:** a script calls every enabled pool, Tavily, all three fetchers and the price provider on the Lightsail instance (simulated mode is sufficient while 1.6 is pending), and accounting rows appear.

## Phase 6 – Verification pipeline and M1

Spec: [M1](features/M1-rumor-verification.md), [ARCHITECTURE §6](ARCHITECTURE.md#6-verification-pipeline).

**Backend**

- [ ] **6.1** `verification` and `verification_event` rows; SSE endpoint with `Last-Event-ID`.
- [ ] **6.2** Orchestrator:
  - each run is an `asyncio` task;
  - concurrency limits;
  - step and run timeouts;
  - on startup, rows still `running` are marked `failed`.
- [ ] **6.3** Step 1 `decompose`: prompt, schema, limit of 5 Facts, `is_key` set by code; implied `license` claims (at most 2, verified first) with their copy-file notes.
- [ ] **6.4** Step 2 plan: targeted searches (tier 1–2 plus the company website, regulator domains for `license` claims), then open searches only when needed. Confirm at which step hits count as usable and test fallback when targeted results are numerous but irrelevant.
- [ ] **6.5** Step 3 search and fetch: blocked domains, dedupe, at most 6 pages per claim, fetcher choice, numbered sentences.
- [ ] **6.6** Step 4 `evidence`:
  - prompt with the page as delimited data;
  - excerpt builder from sentence ids;
  - analyst-rating check, tier lookup, origin grouping and staleness.
- [ ] **6.7** Step 5 `rules/verdict.py`, with unit tests for all 7 rows, mixed-stance groups, staleness and tier 3.
- [ ] **6.8** Step 6 report:
  - `explain` summary and per-claim explanations;
  - `key_facts_sourced`, `next_checks` templates and `next_steps`;
  - the recommendation filter with regenerate, then template fallback.
- [ ] **6.9** Caches and rows:
  - input cache and claim cache;
  - a cache hit copies the result into the user's own row;
  - a request for an input already running attaches to that run.
- [ ] **6.10** Endpoints: `POST /verifications`, `GET /verifications/{id}?level=`, `/recheck`, `/retry`; statuses `running`, `done`, `failed`, `busy`.

**Frontend**

- [ ] **6.11** Home page:
  - rumor text box with a character counter;
  - ticker search placeholder and sample chips;
  - recent checks;
  - a "How FinMirror works" card.
- [ ] **6.12** Progress view: waiting message, one row per claim, fraud card from the `quick` fraud event ("Kết quả sơ bộ"), SSE reconnect (including on `visibilitychange`).
- [ ] **6.13** Report page:
  - summary line and claim cards (verdict badge, label chip, notes);
  - collapsible evidence: source type, date or "không rõ ngày", stale marker;
  - next-step buttons, disclaimer, "TIN ĐỒN MÔ PHỎNG" badge;
  - `failed`/`busy` states with a retry button.

**Tests**

- [ ] **6.14** M1 acceptance tests ([M1 §Acceptance tests](features/M1-rumor-verification.md#acceptance-tests)).

**Exit check:** pasting a real rumor on the live site returns a report with verbatim excerpts within 150 s, and a repeat returns instantly.

## Phase 7 – M3 fraud signals

Spec: [M3](features/M3-fraud-signals.md).

- [ ] **7.1** Lexicon matcher (with and without accents; strong and weak patterns) and its unit tests.
- [ ] **7.2** `fraud` LLM task and validator (catalog, index, quote).
- [ ] **7.3** Merge rules, levels, `quick_check_only`; `fraud_signal` rows; runs in parallel and survives `busy`/`failed` runs; lexicon result sent first as `fraud` `stage: quick`, merged result as `stage: final`.
- [ ] **7.4** Fraud card on the M1 report: sentence highlight, advice, footer.
- [ ] **7.5** M3 acceptance tests, including samples 1 and 3 with lexicon only.

## Phase 8 – M2 ticker profile

Spec: [M2](features/M2-ticker-profile.md).

- [ ] **8.1** `/tickers?q=` autocomplete with the `tradable` flag.
- [ ] **8.2** Ticker runs: question expansion and searches per question (search cache, open search only for `rumors`).
- [ ] **8.3** `findings` task (one call per question), citations turned into evidence, per-finding verdicts, at most 3 Facts per question.
- [ ] **8.4** Section status, `key_facts_sourced`, next checks; Fact findings stored as `claim` rows with `question_id`.
- [ ] **8.4b** Rumors: up to 3 statements, each verified through steps 2–5 in the same run and stored as a `claim` row; never offered in the fact picker; never shown without a verdict.
- [ ] **8.5** Ticker cache (shared, copied into the user's row).
- [ ] **8.6** Frontend:
  - ticker search;
  - progress per question;
  - section cards and the "Ý kiến và dự đoán" block;
  - rumor block as claim cards with verdicts and the note "FinMirror chỉ hiển thị tin đồn kèm kết quả kiểm chứng";
  - the order button or the non-tradable note.
- [ ] **8.7** M2 acceptance tests, plus the filter test on 5 live tickers.

## Phase 9 – M6 level

Spec: [M6](features/M6-level-check.md).

- [ ] **9.1** `GET`/`POST /level-check`, scoring, `PUT /me/level`.
- [ ] **9.2** Explanations stored per level; opening a report at a missing level runs `explain` only, with the sensitivity of the original run.
- [ ] **9.3** Frontend: skippable quiz in the first-run flow; level switcher on every report.
- [ ] **9.4** M6 acceptance tests.

## Phase 10 – M4 simulated trading and Decision Mirror

Spec: [M4](features/M4-decision-mirror.md).

- [ ] **10.1** Account and positions: 100,000,000 VND starting capital, `/portfolio`, `/universe`, lot size, no short selling.
- [ ] **10.2** `/facts?ticker=` returns the user's Fact claims with verdicts.
- [ ] **10.3** `POST /orders`:
  - validation;
  - status `checking`;
  - at most one `checking` order per user (409 otherwise).
- [ ] **10.4** Mirror run (`input_type = order`):
  - picked facts keep their verdicts;
  - free-text reasons go through the pipeline.
- [ ] **10.5** `rules/hold.py` (H1, H2 buy only, H3 buy only) and its unit tests.
- [ ] **10.6** `rules/bias.py`, the `bias` task and validator; biases shown on every order.
- [ ] **10.7** Challenge questions, lesson assignment, `evidence_share`, `mirror_result` stored; `gaps` with `repeat_after_lesson` on every order, and the repeat line in the result UI.
- [ ] **10.8** Execution with re-validation: `executed`, `rejected`; decisions `revise`, `place_anyway`, `cancel`; `failed` plus `/retry`.
- [ ] **10.9** Frontend trade page:
  - side buttons with price label;
  - quantity with % of portfolio;
  - fact checklist and empty state, reasons box;
  - Mirror progress and result;
  - decision buttons and the "Reasoning checked" note.
- [ ] **10.10** Portfolio view (cash, positions, values, price labels).
- [ ] **10.11** M4 acceptance tests, including the demo case and the forbidden-word UI test.

## Phase 11 – M5 catch-up lessons

Spec: [M5](features/M5-catch-up-lessons.md).

- [ ] **11.1** Lesson loader with a startup mapping check; `/lessons`, `/lessons/{id}?order_id=` (no answer keys; "Vì sao bạn nhận bài này" lines built from the order).
- [ ] **11.2** `POST /lessons/{id}/quiz`: server-side grading, `quiz_attempt` rows linked to the order.
- [ ] **11.3** Frontend:
  - lesson page with the "Vì sao bạn nhận bài này" block, and the quiz stepper;
  - "Bài học liên quan" links;
  - "Quay lại lệnh của tôi";
  - "Đã học xong ✓" on the held order, or "Ôn lại" when the gap is a repeat;
  - the **Bài học** list page.
- [ ] **11.4** M5 acceptance tests.

## Phase 12 – M7 journey

Spec: [M7](features/M7-journey.md).

- [ ] **12.1** `/journey` (latest 50 events), `/journey/metrics` (3 metrics plus `knowledge_gaps`), `/journey/compare` (ownership check).
- [ ] **12.2** Frontend: metrics, "Kiến thức cần bổ sung" card, timeline, empty states, compare view (stacked on mobile, with differences highlighted).
- [ ] **12.3** M7 acceptance tests.

**Exit check for phases 7–12:** on the live site, a tester can complete the whole core loop (SPEC §2) from a clean account: check a rumor, open a ticker profile, place an order that is held, take the lesson, revise, compare.

## Phase 13 – M8 judge-ready setup

Spec: [M8](features/M8-judge-setup.md), [ARCHITECTURE §14](ARCHITECTURE.md#14-operations).

- [ ] **13.1** Pick sample 2 (a well-covered ticker in the universe) and finalise sample texts 1 and 3.
- [ ] **13.2** `scripts/pin_samples.py`: run the samples through the real pipeline and pin the results; "Kiểm tra lúc" label and **Kiểm tra lại** button.
- [ ] **13.3** Build `seed/judge_fixture.json` from real runs: verifications 1–2, held order A, executed revision B, quiz attempt, portfolio.
- [ ] **13.4** Apply the fixture in `seed_accounts.py` for the judge, tester and demo roles.
- [ ] **13.5** `POST /accounts/me/reset`: full delete and restore in one transaction; profile-menu button.
- [ ] **13.6** Admin usage page: spend per pool, search quota, error counts, ops toggles (`PUT /admin/ops`).
- [ ] **13.7** Kill switch tested end to end: cached results and the busy message.
- [ ] **13.8** Availability:
  - external uptime monitor on `/healthz`;
  - daily `judge1` check job;
  - SNS emails for downtime, error spikes, pool spend over 80% and search quota over 80%.
- [ ] **13.9** M8 acceptance tests.

## Phase 14 – M9 accuracy benchmark

Spec: [M9](features/M9-accuracy-benchmark.md). Start labelling early; run it once Phase 6 works.

- [ ] **14.1** Write 30–50 claims with two independent labellers, truth sources and `labelled_on`, keeping the class balance and category rules (real denied rumors, unannounced events at real companies, at least 4 `license` claims, at most a third invented companies). Commit the set before the first run.
- [ ] **14.2** `benchmark/run.py`: development pools and search key, caches on by default, `--fresh`, concurrency 3.
- [ ] **14.3** Output files: `summary.json`, `results.jsonl`, `failures.md`.
- [ ] **14.4** Task sets of 10 inputs each for `decompose` (including texts with and without a named fund), `findings`, `explain`, `bias`, `fraud`; review them by hand.
- [ ] **14.5** Model clearance: record the cleared models in `models.yaml` with the run ids.
- [ ] **14.6** Tuning rounds (thresholds, staleness, similarity, domains, prompts); log each run id and what changed.
- [ ] **14.7** Final run on the final config: x/N, per-class recall, confusion matrix, failure cases, median time, plus a manual 5-claim time baseline.

## Phase 15 – Quality pass and user tests

- [ ] **15.1** Guardrails: the recommendation filter passes both test sets; forbidden-word scan over `vi.json` and rendered pages; disclaimers on order and verification screens.
- [ ] **15.2** Privacy: the consent text matches the actual providers and regions; a privacy test confirms no user-text run reaches a training pool.
- [ ] **15.3** Mobile pass at 360 px on every page; check SSE recovery when the phone screen locks.
- [ ] **15.4** Load test: 5 judges at once, each running a fresh check. No errors, runs finish within the timeout, memory stays within the instance.
- [ ] **15.5** Security pass:
  - no secrets in the repo or frontend bundle;
  - CORS locked down;
  - users cannot read other users' data (IDOR tests on every `{id}` endpoint);
  - reset is limited to the user's own account.
- [ ] **15.6** Prompt-injection test: pages containing instructions do not change verdicts or outputs.
- [ ] **15.7** User tests with tester1–8, following the core loop. Write down where they got confused, then fix copy and flow.
- [ ] **15.8** Fix the issues found; re-run all acceptance tests (M1–M9).

**Exit check:** every Must acceptance criterion in SPEC §7 passes on the live site.

## Phase 16 – Deliverables

SPEC §8.

- [ ] **16.1** README:
  - how to run it, the stack, pre-existing assets, open-source libraries;
  - AI tools used, search API, domain list;
  - data sources and their legal basis, the price-source confirmation;
  - operations-only switches;
  - the benchmark score and failure cases;
  - a statement that code and config are frozen after submission.
- [ ] **16.2** User guide: 1 A4 page PDF with the link, 5 judge logins, sample inputs and what to look for, how to reset, the note on simulated data, and that **Kiểm tra lại** or any new text runs the agent live.
- [ ] **16.3** Slides: at most 10 pages, PDF, including the benchmark score with per-class recall and the confusion matrix.
- [ ] **16.4** Video script and recording: at most 3 minutes, MP4, recorded on the live product with the `demo` account.
- [ ] **16.5** Source `.zip` with secrets excluded; check it builds from the zip.

## Phase 17 – Submission, freeze and judging

- [ ] **17.1** Tag the release image; record the tag and config hashes in the README.
- [ ] **17.2** Reset all judge accounts to the fixture; re-pin the sample inputs.
- [ ] **17.3** Check the remaining pool balances and search quota against the expected judging load; adjust caps through ops toggles only.
- [ ] **17.4** Final smoke test from outside the team network: login, all samples, an order, a reset.
- [ ] **17.5** Submit all deliverables.
- [ ] **17.6** During judging: check the admin usage page and alerts daily; use only ops toggles, never code or config changes.

---

## Deferred (only after every Must passes)

- [ ] **S1** Proactive alerts behind `alerts_enabled` ([S1](features/S1-proactive-alerts.md)).
- [ ] **S2** Q&A with citations ([S2](features/S2-cited-qa.md)).
- [ ] **D1** Public registration and admin deletion of abusive accounts ([M8](features/M8-judge-setup.md#accounts)).
