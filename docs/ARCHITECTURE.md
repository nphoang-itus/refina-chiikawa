# refina — Architecture

**Status:** implementation target. Nothing here is built or verified yet unless the feasibility record (§13) says so.

**Authority:** [SPEC-en.md](SPEC-en.md) > [features/](features/README.md) > this document > CHECKLIST.md. This document decides structure, technology and operations. It never changes product behaviour; if it seems to, the SPEC or feature file wins and this file is fixed.

## 1. System overview

```mermaid
flowchart LR
    B["Mobile browser<br/>React SPA (static build)"] -- HTTPS --> C["Caddy<br/>TLS, reverse proxy"]
    C --> A["FastAPI app<br/>1 uvicorn worker"]
    A --> S[("SQLite<br/>persistent volume")]
    A --> L["Amazon Bedrock<br/>Nova 2 Lite"]
    A --> T["Tavily search"]
    A --> F["Allowlisted primary sources<br/>HTML / text PDF"]
    A --> G["Google OpenID Connect<br/>optional sign-in"]
    D["Event tool (development only)<br/>exchange statistics pages"] -. "reviewed YAML in the repo" .-> A
```

- One public HTTPS origin. Caddy terminates TLS and forwards to the app. The app serves both the API (`/api/*`, `/healthz`) and the built frontend files.
- Same origin is deliberate: the session cookie stays first-party (`SameSite=Lax`), which Safari on iPhone would block if the frontend were hosted on another site; no CORS; one CSP; frontend and API always deploy together (SPEC §6).
- One Lightsail instance runs Caddy and the app with Docker Compose. SQLite lives on a Docker volume on the instance disk.
- External calls go only from the backend: Bedrock (LLM), Tavily (search), the safe fetcher (allowlisted sources) and Google's token endpoint and keys during sign-in. The browser never calls them and never sees a key; it only follows the redirect to Google's sign-in page.
- Accounts are optional and minimal (F8): a keyed hash of the Google subject, no profile data.
- Real-event content and historical prices are built before release by a development tool and committed as reviewed YAML; the running app calls no price provider (F10).
- No queue, scheduler, background worker or separate frontend host.

## 2. Technology choices

| Part | Choice | Why |
| --- | --- | --- |
| Language and runtime | Python 3.12 | SPEC §6 |
| Web framework | FastAPI, one uvicorn worker, Pydantic v2 | SPEC §6; one worker makes in-process locks, the run registry and the concurrency semaphore correct (F6) |
| Review runs | Server-owned `asyncio` tasks; the page polls `GET /api/reviews/{id}` | Honest stage progress, survives locked screens and lost connections, no proxy timeout limit (SPEC §3.3, F3); no queue or worker process needed |
| Settings and config | `pydantic-settings` for environment variables; `PyYAML` + Pydantic models for YAML config | Typed, validated at startup; numbers marked *(config)* in features live here |
| Storage | SQLite through stdlib `sqlite3`, WAL, one connection, one `asyncio.Lock` | F6 atomic reservation and idempotency; queries take milliseconds; no ORM or migration tool needed |
| LLM | Amazon Bedrock, **Nova 2 Lite** for all four tasks; reasoning off by default | Bedrock does not train on prompts (SPEC §4.1). Low reasoning on `evidence` was slower and less stable in P1 (§13), so it is only a measured option, like Nova Pro, on the held-out set (F7, P10.4) |
| LLM client | `boto3` Bedrock Runtime **Converse** API with a forced tool call for JSON output, called through `asyncio.to_thread` | Structured output (F4 “Prompts”); boto3 is synchronous |
| Search | Tavily, `search_depth: basic`, `include_domains`, called with `httpx` | Free plan (1,000 credits/month ≈ 500 reviews at 2 searches each); domain filtering (F4 step 3) |
| HTTP and fetch | `httpx` with a custom safe fetcher | IP pinning with SNI, manual redirects, `trust_env=False` (F6) |
| HTML text | `trafilatura` (XML output) with an `lxml` body-text fallback; `lxml` XPath region for allowlist entries with `content_xpath` | Main-text extraction; XML keeps list and block boundaries for sentence ends (F4 step 4) |
| PDF text | `pypdfium2`; `pypdf` kept as the alternative if it tests better on real disclosures | Better Vietnamese text extraction; permissive licences (PyMuPDF is AGPL and not used) |
| Vietnamese text | Own modules: NFC normalisation, regex sentence splitter, diacritic-insensitive span matching with an offset map (`unicodedata`), regex date parser; `tzdata` for `Asia/Ho_Chi_Minh` | No suitable small library; Unidecode is GPL and loses offsets |
| Frontend | React + TypeScript, built with Vite into static files; Tailwind CSS; a few small own components in the shadcn/ui style (native `<dialog>`, `<details>`, radio inputs), no component library; Be Vietnam Pro (body) and Bricolage Grotesque (display headings) bundled with `@fontsource/be-vietnam-pro` and `@fontsource/bricolage-grotesque`; icons from `lucide-react` (inline SVG, tree-shaken) | Report and practice screens have nested data and many states; types generated from the API schema keep frontend and backend in step; Vite output has no inline scripts, so the strict CSP holds (F6); both fonts cover Vietnamese (OFL 1.1) and, like the icons, is served from the app's own origin |
| API types | `openapi-typescript` generates TypeScript types from FastAPI's `/openapi.json` | One source of truth for the report and error schemas |
| Google sign-in | OpenID Connect authorization code with PKCE, implemented in `accounts.py`: `httpx` for the token request, `PyJWT[crypto]` (`PyJWKClient`) to verify the ID token against Google's published keys | Small and explicit; no auth framework or session library; only `sub` is used (F8) |
| Price charts | Own inline SVG line chart component | A few dozen points per event; no chart library needed under the CSP |
| Event tool | `tools/events/` scripts using the backend's own dependencies (httpx, lxml); no third-party price library; never imported by the app | Historical closes fetched once per event and cross-checked with exchange pages (F10, §13 row 9) |
| Hosting | Amazon Lightsail, 2 GB plan, `ap-southeast-1`, static IP, Docker Compose (Caddy + app) | Persistent disk for SQLite, HTTPS via Caddy, covered by AWS credits (to verify, §13) |
| Hostname and TLS | One public host name, currently `refina-chiikawa.duckdns.org`; Caddy automatic certificates (Let's Encrypt, ZeroSSL fallback left enabled). A former host name may redirect to it | Free DuckDNS name, no domain purchase |
| Tooling | Backend: `uv` + `pyproject.toml`, `ruff` (format and lint), `mypy`, `pytest`, `respx`, `pytest-socket`. Frontend: `pnpm`, ESLint, Prettier, `tsc`, Vitest; Playwright (dev only) for `pnpm screens`, a screenshot script with the review API mocked | No CI: these run locally before every push |

Not used: Postgres, ORMs, Alembic, Next.js or server-side rendering, a separate frontend host, Celery or other queues, Bedrock AgentCore, browser automation, OCR, a second LLM or search provider.

## 3. Repository layout

```text
backend/
  pyproject.toml, uv.lock
  Dockerfile
  app/
    main.py              app factory: middleware, routers, built frontend files, startup checks
    settings.py          environment variables (pydantic-settings)
    config.py            YAML config loading and validation
    errors.py            error envelope and codes
    middleware.py        request ID, security headers, origin check, no-store
    session.py           cookie issue/lookup, expiry
    prompts.py           versioned prompt loading (prompts/<task>.v<n>.md)
    accounts.py          Google OIDC (state, nonce, PKCE, ID token checks), account key, guest merge, export, deletion
    api/
      health.py          GET /healthz
      scenarios.py       GET /api/scenarios
      practice.py        POST /api/practice
      reviews.py         POST /api/reviews, GET /api/reviews/{id}, POST /api/reviews/{id}/recheck
      session_api.py     DELETE /api/session
      auth.py            GET /api/auth/google/start, /callback, POST /api/auth/sign-out
      me.py              GET /api/me, PUT /api/me/settings, GET /api/me/export, DELETE /api/me
      path.py            GET /api/path
      lessons.py         POST /api/lessons, GET /api/lessons, GET /api/lessons/{id}, POST /api/quiz-answers
      events.py          GET /api/events, GET /api/events/{id}
      generated.py       POST /api/generated-scenarios, GET /api/generated-scenarios/{id}
    db/
      schema.sql         full schema, applied at startup if missing
      store.py           connection, lock, transactions, cleanup
      repos.py           sessions, snapshots, idempotency, usage, quota charges, flags
    practice/
      maths.py           consequences (Decimal)
      scenarios.py       content loading and checks
      reflect.py         LLM task `reflect` + curated fallback
      events.py          event loading and checks (F10)
    learning/
      topics.py          topic loading and content checks
      progress.py        completed scenarios, guest/account ownership, merge
      lesson.py          LLM task `lesson` + checks + authored fallback
      quiz.py            question choice and grading
      mastery.py         mastery levels, order level and the path suggestion
      habits.py          decision habits computed from completions (F9)
      generate.py        LLM task `scenario` + checks, names pool (F11)
    verification/
      pipeline.py        orchestration, deadline, limitations, coverage
      extract.py         LLM task `extract`
      select_facts.py
      search.py
      documents.py       fetch + parse + split
      evidence.py        LLM task `evidence` + pre-filter
      validate.py        decisive/context rules, excerpts, same origin
      verdict.py
      explain.py         LLM task `explain`
      signals.py         F5 signal validation
      report.py          report model and summary
    providers/
      llm_bedrock.py     Converse adapter, eligibility check, usage
      search_tavily.py
      fetcher.py         safe fetcher
    text/
      normalize.py       NFC, whitespace, digest
      spans.py           diacritic-insensitive matching with offset map
      sentences.py       sentence splitter
      dates.py           date parser
      html.py            trafilatura/lxml extraction
      pdf.py             PDF text extraction and quality check
    guardrails/
      recommendation_filter.py
    budget.py            reservations, caps, kill switch, semaphore
    runs.py              run registry: start, stage updates, semaphore with wait, interrupted-run recovery
    ops.py               CLI: `python -m app.ops kill-switch on|off|status`, `usage`
    eval.py              CLI: `python -m app.eval --cases ../eval/cases.yaml` (in-process, real providers)
  config/
    app.yaml             limits, caps, timeouts, presets, origins
    providers.yaml       LLM and search provider settings
    sources.yaml         source allowlist (F4 step 4)
    extra-ca.pem         missing intermediate certificates only (§5.3)
    filter.yaml          recommendation filter phrases and allowed phrases
  content/
    scenarios/          about ten fictional lessons (scenario_a.yaml, scenario_b.yaml, …)
    topics/             topic key points, authored lessons, question banks (F9)
    events/             reviewed real events with sources and session prices (F10)
    habits/             authored habit notes (F9)
    fictional_names.yaml  invented company, group and person names for generated scenarios (F11)
  prompts/
    extract.v1.md, evidence.v1.md, explain.v1.md, reflect.v1.md, lesson.v1.md, scenario.v1.md
  tests/
    unit/, api/, fixtures/ (HTML pages, text PDFs, scanned and legacy-font PDFs, LLM outputs)
frontend/
  package.json, pnpm-lock.yaml, vite.config.ts, tsconfig.json, eslint.config.js
  index.html
  src/
    main.tsx, App.tsx    hash router: #/, #/guide, #/help, #/path, #/practice/<id>, #/event/<id>, #/lessons/<id>, #/check, #/report/<id>
    api/client.ts        fetch wrapper: idempotency keys, same-key replay, error mapping
    api/schema.d.ts      generated by openapi-typescript (committed)
    copy/vi.json         the single Vietnamese copy file
    copy/t.ts            t(key, params) with {name} placeholders
    lib/maths.ts         pure maths (BigInt VND, basis points, round half up)
    state/consent.ts     in-memory consent for the page session
    components/ui/       small own components: button, card, choice inputs, badge, stepper, sheet (dialog), alert, state screen
    components/          shared pieces: Disclaimer, VerdictBadge, EvidenceList, SignalList
    screens/             Home, Path, Practice, Event, Lesson, Check, Report; account sheet
    styles.css           Tailwind entry
  tests/                 Vitest: maths (shared table), copy keys, api client
shared/
  maths_cases.json       one maths table used by pytest and Vitest (F2, F10)
tools/
  events/                event tool: fetch_sessions.py, check_sources.py, discover.py (development only, F10)
eval/
  cases.yaml             held-out cases (F7), labelled before tuning
  smoke.py               1–2 live reviews through the public URL
  results/               versioned result files written by `app.eval`
scripts/
  check.sh               the one pre-push check (no CI): backend + frontend lint, types, tests, API type drift
infra/
  docker-compose.yml, Caddyfile, .env.example
README.md, AGENTS.md
```

## 4. Request handling

### 4.1 Common path

1. Caddy forwards with `X-Forwarded-For`. Uvicorn runs with `--proxy-headers --forwarded-allow-ips` set to the Compose network (the app port is not published to the host, so only Caddy can reach it).
2. Middleware assigns a request ID, checks `Origin` on `POST`/`DELETE`, sets security headers (CSP from F6: `script-src 'self'` strict, `style-src 'self' 'unsafe-inline'` for runtime-injected component styles; `X-Content-Type-Options: nosniff`; `Referrer-Policy: no-referrer`) and `Cache-Control: private, no-store` on API responses.
3. Session lookup (F1): only `GET` creates a session; `POST`/`DELETE` without one get `401 no_session`.
4. Idempotency (F6) for the POST endpoints that can call AI or change progress, before any work.

### 4.2 Practice

`POST /api/practice` → validate → maths (`Decimal`, round half up) → if a reason exists: consent, kill switch, reflection quota, reservation → `reflect` (timeout 15 s) → validate span and filter → response, or curated fallback (F2 table).

### 4.3 Lesson

`POST /api/lessons` → validate as practice → record the scenario as done → if consent: kill switch, lesson quota (per account when signed in), reservation → `lesson` (timeout 20 s) → key-point, span, entity and filter checks → store the lesson and its chosen questions → response, or the authored lesson (F9 table). `POST /api/quiz-answers` grades against the authored bank and recomputes the topic's mastery in the same transaction.

`POST /api/generated-scenarios` answers `503 generation_unavailable` while `learning.scenario.enabled` is `false` (F11, retired). The real-event library grows offline instead: `app.ops demand` (counts only) → `tools/events/discover.py` (search, safe fetch, verbatim sentence selection, exchange sessions, automatic filters) → unreviewed draft → owner approval → commit and deploy (F10).

### 4.4 Sign-in

`GET /api/auth/google/start` stores `state`, `nonce` and the PKCE verifier for the session and redirects. The callback checks `state`, exchanges the code with `httpx` (timeout 10 s), verifies the ID token with `PyJWKClient` (keys cached in memory), computes the account key as HMAC-SHA256 of `sub`, merges guest progress and rotates the session in one transaction, then redirects to `/#/path` (F8).

### 4.5 Review

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API
    participant P as Pipeline task
    participant L as Bedrock
    participant T as Tavily
    participant W as Sources
    B->>A: POST /api/reviews (key, text, consent)
    A->>A: validate, quotas (+ running), same-text reuse, slot (wait ≤ 10 s)
    A->>P: start run task (deadline 90 s), record running/analysing
    A-->>B: 202 report_id
    loop every 2 s
        B->>A: GET /api/reviews/{id}
        A-->>B: running + stage
    end
    P->>L: extract
    P->>T: search (≤ 2)
    P->>W: fetch (≤ 3 documents, in parallel)
    P->>L: evidence (batched)
    P->>P: validate, verdict
    P->>L: explain (batched)
    P->>A: store snapshot (done), charge quota
    B->>A: GET /api/reviews/{id}
    A-->>B: done + report
```

- Runs are `asyncio` tasks held in an in-process registry, not tied to the request. A client disconnect cannot cancel a run, its settlement or its stored result.
- Concurrency: an in-process `asyncio.Semaphore(4)`; a new review waits up to 10 s for a slot, then gets `503 busy (capacity)`. One running review per session.
- On startup, runs left `running` by a restart are marked `failed (interrupted)` (F6).
- Documents are fetched in parallel with `asyncio.gather`, each with its own timeout.
- CPU work (HTML/PDF parsing, splitting) runs in `asyncio.to_thread`.
- Each external call goes through `budget.reserve()` → call → `budget.settle()`.

## 5. Providers

### 5.1 Bedrock (LLM)

- One adapter `generate(task, system, user, schema)` returning a validated Pydantic object plus usage.
- The adapter refuses any task when the configured provider has `trains_on_input: true` (F6). There is no fallback provider.
- Converse request: `toolConfig` with one tool whose `inputSchema` is the task schema and `toolChoice` forcing it. No `temperature` or other sampling parameters.
- Reasoning: off for every task by default. The adapter supports `reasoning: low` per task (Converse `additionalModelRequestFields.reasoningConfig`), which works with forced tool choice but took 10–30 s on `evidence` in P1 and once returned no tool output (§13). It is enabled only if P10.4 shows fewer false confident conclusions within the time limits; a response without tool output counts as a schema failure (one retry).
- Model ID: `global.amazon.nova-2-lite-v1:0` called from `ap-southeast-1` (the only Nova 2 Lite profile there; §13 row 1). A global profile may process requests in any AWS commercial region, so the consent text (`consent.body`) says that pasted text and reasons are processed by Amazon Bedrock and may be processed outside Vietnam (SPEC §7).
- boto3 client: `read_timeout` per task, `retries={"total_max_attempts": 1}` (no hidden retries that spend unreserved credit); the single schema retry is done by the adapter and reserved separately.
- Credentials: a Bedrock API key in `AWS_BEARER_TOKEN_BEDROCK`, or an IAM user limited to `bedrock:InvokeModel` on the chosen profile and model ARNs. Lightsail has no instance role.

### 5.2 Tavily (search)

- `POST /search` with `query`, `include_domains`, `max_results: 5`, `search_depth: basic`, and `include_raw_content: "text"` when an allowlist entry uses `read_via: search_text` (F4); bearer key; timeout 10 s.
- Daily cap on search calls in config; Tavily's own pay-as-you-go stays off.

### 5.3 Safe fetcher

- Accept only URLs from search results whose host matches `sources.yaml`.
- Resolve DNS once, reject non-public addresses, connect to the checked IP with `extensions={"sni_hostname": host}` and a `Host` header; certificate verification on.
- Some Vietnamese government sites send incomplete certificate chains (hnx.vn omits `GlobalSign GCC R3 EV TLS CA 2025`). The fetcher trusts `certifi` plus a project file `backend/config/extra-ca.pem` holding only such missing intermediates, each with a comment naming its source URL; verification is never disabled.
- Redirects followed manually (≤ 3), each re-checked. `trust_env=False`. Size and time limits from config. PDF detected by `%PDF-` magic bytes.
- The transport is injectable so tests mock it with `respx`.

### 5.4 Google (sign-in)

- Endpoints from Google's discovery document, fixed in config (authorization, token, JWKS URI, issuer); no call is made when sign-in is not configured.
- Scope `openid`, `prompt=select_account`, `code_challenge_method=S256`. Redirect URI `https://<host>/api/auth/google/callback`, registered in the OAuth client the owner creates (§13 row 8).
- Tests mock the token endpoint with `respx` and sign ID tokens with a local test key.

## 6. Configuration

Environment variables (names only; values never in the repo):

| Name | Purpose |
| --- | --- |
| `REFINA_ENV` | `development` or `production` |
| `REFINA_PUBLIC_ORIGIN` | Release origin, `https://` plus `SITE_ADDRESS`; requests from any other origin are refused and the Google redirect URI is built from it |
| `REFINA_DB_PATH` | SQLite file path on the volume |
| `REFINA_IP_HASH_SALT` | Salt for hashing client IPs |
| `REFINA_FORWARDED_ALLOW_IPS` | Trusted proxy addresses for uvicorn |
| `AWS_BEARER_TOKEN_BEDROCK` | Bedrock API key (or `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` of the restricted IAM user) |
| `AWS_REGION` | `ap-southeast-1` |
| `TAVILY_API_KEY` | Tavily production key |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | OAuth client created by the owner; sign-in is hidden when unset |
| `REFINA_ACCOUNT_KEY_SECRET` | Secret for the HMAC account key; changing it orphans every account |
| `SITE_ADDRESS` | Caddy site address: the one public host name |
| `LEGACY_SITE_ADDRESS` | Optional former host name; Caddy only redirects it (308) to `SITE_ADDRESS` |

`config/app.yaml` (defaults from the feature files):

```yaml
origins_dev: ["http://localhost:8000", "http://localhost:5173"]
practice:
  budget_presets: [500000, 2000000, 5000000]
  budget_default: 2000000
  budget_min: 100000
  budget_max: 100000000
events:                      # real-event order simulation (F10); fees and rules live in each event file
  budget_presets: [20000000, 50000000, 100000000]
  budget_default: 50000000
  budget_min: 10000000
  budget_max: 1000000000
review:
  min_chars: 20
  max_chars: 3000
  max_claims: 8
  max_checked_facts: 2
  results_per_query: 5
  max_documents: 3
  deadline_s: 90
  poll_interval_s: 2
  poll_give_up_after_deadline_s: 30
  capacity_wait_s: 10
  sentences_per_document: 150
  max_sentence_ids: 3
  excerpt_max_chars: 400
  search_press_context: false
timeouts_s: { extract: 20, evidence: 30, explain: 15, reflect: 15, lesson: 20, scenario: 30, search: 10, fetch_connect: 5, fetch_total: 15, google: 10 }
html: { max_bytes: 5242880 }
search_text: { min_body_chars: 200 }
pdf: { max_pages: 20, max_bytes: 10485760, min_valid_char_ratio: 0.95 }
quotas: { window_hours: 24, reviews_per_session: 10, reflections_per_session: 20, lessons_per_subject: 20, scenarios_per_subject: 10, reviews_per_ip: 60, concurrent_reviews: 4, running_reviews_per_session: 1, signins_per_ip_per_hour: 20 }
learning:
  quiz_questions: 3
  min_questions_per_topic: 4
  mastery_window: 3
  mastery_correct_needed: 2
  lesson: { min_sections: 2, max_sections: 4, heading_max_chars: 80, body_max_chars: 600, personal_max_chars: 300, habit_max_chars: 300 }
  order_levels:                # F10: topics that must be understood for each level
    limit: [topic_lot_and_tick, topic_price_band]
    full: [topic_lot_and_tick, topic_price_band, topic_fees_tax_settlement]
  concepts:                    # F10: each concept card's order topic
    lot_and_tick: topic_lot_and_tick
    price_band: topic_price_band
    settlement: topic_fees_tax_settlement
    fees_tax: topic_fees_tax_settlement
    locked_session: topic_price_band
  habits:                      # F9: over the last completions
    window: 5
    price_move_pct: 3
    min_buys: 2
    large_share: { last: 3, min_count: 2, min_share: 0.5 }
  scenario:                    # F11 output limits
    title_max_chars: 80
    setup_items: [2, 4]
    evidence_items: [0, 2]
    item_max_chars: 400
    reason_max_chars: 120
    reflection_max_chars: 300
    question_max_chars: 160
    returns: { favourable: 0.10, adverse: -0.20 }
accounts:
  signed_in_session_days: 30
  inactive_account_days: 90
  signin_state_minutes: 10
  notice_version: 1
  store_reasons_version: 1
signals: { max_shown: 6 }
retention: { session_hours: 24, usage_days: 30, cleanup_batch: 100 }
idempotency: { pending_grace_s: 30 }
```

`config/providers.yaml`:

```yaml
llm:
  provider: bedrock
  region: ap-southeast-1
  trains_on_input: false
  processing_location: "AWS global cross-region (may be outside Vietnam)"
  model_id: "global.amazon.nova-2-lite-v1:0"
  price_per_million_tokens: { input: 0.41, output: 3.39 }   # standard tier, ap-southeast-1
  daily_cap_usd: 1.5
  tasks:
    extract:  { max_input_tokens: 16000, max_output_tokens: 2000, reasoning: off }
    evidence: { max_input_tokens: 96000, max_output_tokens: 3000, reasoning: off }   # if set to low, reasoning tokens count as output
    explain:  { max_input_tokens: 32000, max_output_tokens: 800,  reasoning: off }
    reflect:  { max_input_tokens: 16000, max_output_tokens: 400,  reasoning: off }
    lesson:   { max_input_tokens: 16000, max_output_tokens: 1500, reasoning: off }
    scenario: { max_input_tokens: 12000, max_output_tokens: 2500, reasoning: off }
search:
  provider: tavily
  depth: basic
  daily_cap_calls: 150
```

Before calling Bedrock, the adapter checks the serialized input size in UTF-8 bytes and reserves against the configured input and output token ceilings. `config/sources.yaml` follows the F4 step 4 shape. `config/filter.yaml` holds the phrase groups and allowed phrases from F6. All files are validated at startup; the app refuses to start on an invalid file.

## 7. Data model (SQLite)

```sql
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);           -- schema_version, flags
CREATE TABLE sessions (
  id TEXT PRIMARY KEY,                 -- SHA-256 of the cookie token
  account_id TEXT,                     -- null for a guest session
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL);
CREATE TABLE accounts (
  id TEXT PRIMARY KEY,                 -- random id
  key TEXT NOT NULL UNIQUE,            -- HMAC-SHA256 of the Google sub
  notice_version INTEGER NOT NULL, notice_at TEXT NOT NULL,
  store_reasons INTEGER NOT NULL DEFAULT 0, store_reasons_version INTEGER, store_reasons_at TEXT,
  created_at TEXT NOT NULL, last_signin_at TEXT NOT NULL);
CREATE TABLE signin_states (
  state TEXT PRIMARY KEY, session_id TEXT NOT NULL, nonce TEXT NOT NULL,
  code_verifier TEXT NOT NULL, expires_at TEXT NOT NULL);
-- progress rows belong to exactly one owner: a guest session or an account
CREATE TABLE completions (
  id INTEGER PRIMARY KEY, session_id TEXT, account_id TEXT,
  scenario_id TEXT NOT NULL, choice TEXT NOT NULL, allocation_pct REAL NOT NULL,
  reason_preset TEXT, reason_text TEXT,  -- only for accounts with store_reasons on
  created_at TEXT NOT NULL);
CREATE TABLE lessons (
  id TEXT PRIMARY KEY, session_id TEXT, account_id TEXT,
  scenario_id TEXT NOT NULL, topic_id TEXT NOT NULL,
  mode TEXT NOT NULL, fallback_reason TEXT,
  lesson_json TEXT NOT NULL,           -- sections and personal note as shown
  question_ids TEXT NOT NULL,          -- JSON list
  created_at TEXT NOT NULL);
CREATE TABLE generated_scenarios (    -- F11; owned like other progress
  id TEXT PRIMARY KEY, session_id TEXT, account_id TEXT,
  topic_id TEXT NOT NULL, habit_id TEXT,
  scenario_json TEXT NOT NULL,         -- the checked scenario as shown, with code-set returns
  created_at TEXT NOT NULL);
CREATE TABLE quiz_answers (
  lesson_id TEXT NOT NULL, question_id TEXT NOT NULL, topic_id TEXT NOT NULL,
  option_id TEXT NOT NULL, correct INTEGER NOT NULL, created_at TEXT NOT NULL,
  PRIMARY KEY (lesson_id, question_id));
CREATE TABLE snapshots (               -- one row per review run
  id TEXT PRIMARY KEY, session_id TEXT NOT NULL, prior_id TEXT,
  digest TEXT NOT NULL,
  state TEXT NOT NULL,                 -- running | done | failed
  stage TEXT,                          -- analysing | searching | reading | preparing
  error_code TEXT, error_reason TEXT,  -- for failed runs
  started_at TEXT NOT NULL, checked_at TEXT,
  status TEXT,                         -- done | incomplete (report status)
  report_json TEXT,                    -- null until done
  expires_at TEXT NOT NULL);
CREATE INDEX snapshots_session_digest ON snapshots (session_id, digest, checked_at);
CREATE TABLE idempotency (
  session_id TEXT NOT NULL, endpoint TEXT NOT NULL, key TEXT NOT NULL,
  request_digest TEXT NOT NULL, state TEXT NOT NULL,   -- pending | done | failed
  status_code INTEGER, response_json TEXT,
  started_at TEXT NOT NULL, expires_at TEXT NOT NULL,
  PRIMARY KEY (session_id, endpoint, key));
CREATE TABLE usage (
  id INTEGER PRIMARY KEY, provider TEXT NOT NULL, task TEXT NOT NULL,
  day TEXT NOT NULL, reserved_cost REAL NOT NULL, actual_cost REAL,
  state TEXT NOT NULL,                 -- reserved | settled | kept
  created_at TEXT NOT NULL);
CREATE INDEX usage_provider_day ON usage (provider, day);
CREATE TABLE quota_charges (
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL,   -- review_session | review_ip | reflection | lesson | scenario | signin_ip
  subject TEXT NOT NULL,               -- session id, account id or salted IP hash
  created_at TEXT NOT NULL);
CREATE INDEX quota_kind_subject ON quota_charges (kind, subject, created_at);
```

- Times are UTC ISO 8601 text.
- The kill switch is `meta` key `kill_switch` (`on`/`off`), read before every external call and changed by `python -m app.ops kill-switch on|off` (a second process; WAL and `busy_timeout` make this safe).
- Quotas count `quota_charges` rows inside the rolling window. Reset deletes session rows but keeps `quota_charges` (F1).
- No pasted text or raw IP is stored. Reason text is stored only in `completions` of an account with `store_reasons` on, and is cleared when it is turned off (SPEC §5, F8). Reports may hold short input spans.
- Mastery, the order level and habits are computed from `quiz_answers` and `completions` when read; they are not stored separately.
- Deleting an account deletes its `sessions`, `completions`, `lessons`, `generated_scenarios` and `quiz_answers` rows in one transaction.
- Schema changes are new `ALTER`/`CREATE` statements guarded by `schema_version`; there is no migration tool.

## 8. Frontend

- React + TypeScript single-page app built by Vite into `frontend/dist/` (hashed file names). FastAPI serves `dist/` at `/`: `/assets/*` with `Cache-Control: public, max-age=31536000, immutable`, `index.html` with `no-cache`. Hash routes (`#/report/<id>`) avoid server-side route handling.
- Rendering is text only: JSX escaping everywhere; `dangerouslySetInnerHTML` is forbidden (lint rule). No external fonts, scripts or images, so CSP stays `default-src 'self'`.
- `t(key, params)` reads `copy/vi.json` (bundled at build time). Every visible string comes from it; a Vitest test fails on keys used in code but missing from the file.
- Numbers marked *(config)* that the page needs (text bounds, polling interval, still-running threshold) come from `GET /api/scenarios` `client`, never from frontend constants.
- `lib/maths.ts` is pure (BigInt VND, returns in basis points, round half up) and is tested against `shared/maths_cases.json`, the same table pytest uses.
- `api/client.ts` wraps `fetch` with idempotency keys (`crypto.randomUUID()`), `credentials: "same-origin"` and error mapping to copy keys. A `useReviewRun(id)` hook polls every 2 s, pauses on `visibilitychange` when hidden, and stops on `done` or `failed`. Request and response types come from `api/schema.d.ts`, regenerated with `pnpm gen:api` whenever the backend schema changes.
- State (consent, pasted text, the scenario in progress) lives in React state and module variables only; nothing in `localStorage` or `sessionStorage`. Saved progress comes from the server (F8).
- The price chart is an own inline SVG component; it draws only the closes it is given, so the before view never receives post-decision closes (F10).
- `components/ui/` holds a few small own components (button, card, choice inputs, badge, stepper, sheet on native `<dialog>`, alert, state screen); collapsible parts use `<details>` and choices use native radio inputs. No component library (Radix and similar) is added. Tailwind tokens define the colours, type scale and radius; no brand assets.
- Fonts: Be Vietnam Pro from `@fontsource/be-vietnam-pro` (weights 400–700) for body text through the `--font-sans` token, and Bricolage Grotesque from `@fontsource/bricolage-grotesque` (weights 600–800) for `h1`, `h2` and other display text through the `--font-display` token; each swaps in one place. Both are imported through the per-weight CSS files, which carry `unicode-range` per subset; the per-subset files have none and make the browser compose stacked Vietnamese marks (ồ, ề) from the Latin file. Icons: `lucide-react`, decorative only (`aria-hidden`) and always next to text.
- Illustrations: a few [Open Peeps](https://www.openpeeps.com/) characters (Pablo Stanley, CC0), bundled as SVG files in `frontend/src/assets/peeps/` and shown with `<img>`; sources and licences in `frontend/src/assets/CREDITS.md` for the submission asset declaration.
- Visual rules for the redesign are in [UI-DESIGN.md](UI-DESIGN.md).
- Desktop-first layout designed at 1280 px, still working from 360 px; touch targets ≥ 44 px.
- Development: `pnpm dev` runs Vite with a proxy for `/api` and `/healthz` to the local backend, so the browser still sees one origin.

## 9. Testing

| Layer | Tools | Network |
| --- | --- | --- |
| Unit and API | `pytest`, FastAPI `TestClient`, `respx` for httpx, a fake Bedrock adapter, fixture documents, a fake Google token endpoint with locally signed ID tokens | Blocked by `pytest-socket` |
| Frontend | Vitest (maths with `shared/maths_cases.json`, copy keys, api client with mocked `fetch`), `tsc --noEmit`, ESLint | None |
| Live smoke | `eval/smoke.py <url>`: 1–2 reviews through the public URL | Real, opt-in, spends credit |
| Held-out evaluation | `python -m app.eval --cases ../eval/cases.yaml` on the server, in-process (user quotas do not apply; usage reservations and daily caps do) | Real, opt-in, spends credit |

Without CI, every developer and agent runs `scripts/check.sh` before every push. It runs `ruff format --check`, `ruff check`, `mypy`, `pytest` (backend), `pnpm lint`, `pnpm typecheck`, `pnpm test` (frontend), and regenerates `api/schema.d.ts` from the app's OpenAPI schema to fail on any difference. Exact commands are recorded in README and AGENTS.md once the skeleton exists and they have been run.

## 10. Deployment

| Item | Setting |
| --- | --- |
| Instance | Lightsail Linux, 2 GB RAM plan, `ap-southeast-1`, static IP attached |
| Firewall | 80 and 443 open; 22 limited to the team's IPs |
| Runtime | Docker Engine with the Compose plugin |
| Services | `caddy` (official image; ports 80/443; volumes `caddy_data`, `caddy_config`) and `app` (volume `app_data` at `/data`) |
| Image | Multi-stage `backend/Dockerfile` (build context: repo root): stage 1 `node` + `pnpm build` → `frontend/dist`; stage 2 Python 3.12 slim with `uv sync --frozen`, copies the app and `dist/` |
| Memory | Add 2 GB swap on the instance so the frontend build does not run out of memory |
| Restart | `restart: unless-stopped` for both |
| Logs | Docker `json-file` driver with `max-size: 10m`, `max-file: 3` for both services, so logs cannot fill the disk |
| Alerts | Lightsail metric alarm on the instance status check, notifying the team by email; an external check of `/healthz` before and during judging |
| Certificate | Issued at the first deploy and kept in the `caddy_data` volume; never delete that volume, to stay clear of certificate rate limits near submission |
| Secrets | `infra/.env` on the server, mode 600, never committed; `infra/.env.example` lists names only |
| Deploy | On the server: `git pull`, then `docker compose up -d --build` in `infra/` |
| Health | `curl https://<host>/healthz` |
| Rollback | `git checkout <previous commit>` and rebuild |

Caddyfile: one site block `{$SITE_ADDRESS}` with `encode zstd gzip` and `reverse_proxy app:8000`; no response timeout override (Caddy has none by default), so long review requests pass. The `caddy_data` volume keeps certificates across restarts. A second block for `LEGACY_SITE_ADDRESS` only redirects to the site address; when the variable is unset it listens for a name that never resolves. Changing the host name also needs the new redirect URI in the Google OAuth client.

The app container runs uvicorn as a non-root user with one worker. SQLite data does not need backups: it holds only 24-hour private snapshots and counters.

Cost guard outside the app: an AWS Budgets alert on the account for Bedrock and Lightsail spend.

## 11. Observability

- JSON logs to stdout (collected by Docker): request ID, endpoint, status, step timings, provider, usage, error codes.
- Never logged: pasted text, reasons, claims, spans, excerpts, cookies, raw IPs, keys (F6). A test scans captured logs for fixture texts and key values.
- `python -m app.ops usage` prints today's reserved and settled usage per provider.

## 12. Security summary

| Threat | Control |
| --- | --- |
| Cost abuse | Session, IP and global caps; one running review per session; atomic reservation; concurrency limit; kill switch; Budgets alert |
| SSRF | Allowlist-only fetch, IP checks, pinned connections, re-checked redirects, size and time limits |
| XSS | Text-only rendering (JSX escaping, no `dangerouslySetInnerHTML`); CSP with strict `script-src 'self'`; no LLM HTML |
| Prompt injection from sources | Source text wrapped as data; outputs validated against schemas, sentence ids and spans; verdicts by code |
| Cross-session access | Session-scoped queries; `404` for foreign IDs |
| CSRF | `Origin` check on state-changing requests; `SameSite=Lax` cookie |
| Secret leaks | Keys only in server env; `.env` ignored by git; log scanning test |
| Advice or safety wording | Recommendation filter on all generated text; fixed labels from copy |
| Sign-in attacks | `state`, `nonce`, PKCE, ID token checks, session rotation on sign-in, IP rate limit |
| Personal data | No profile data stored; reasons only with consent; export and deletion; retention limits (F8) |
| Wrong facts about real companies | Event text reviewed by the owner, every sentence cited with an exact excerpt, no runtime generation of company facts; lessons may not name other companies (F9, F10); generated scenarios use only code-chosen invented names and are rejected on any ticker-like code or real issuer name (F11) |

## 13. Feasibility record

SPEC §9 requires non-secret evidence here. Update each row with what was observed and from where; never paste keys or account identifiers.

| # | Question | Evidence so far | Status |
| --- | --- | --- | --- |
| 1 | Nova 2 Lite inference profile ID (prefer `apac.`) works from the deployed host with Vietnamese input, forced tool choice, and reasoning on `evidence` | From a developer machine (P1.2): in `ap-southeast-1` the only Nova 2 Lite profile is `global.amazon.nova-2-lite-v1:0` (no `apac.`); regional alternatives are `jp.` (from `ap-northeast-1`), `us.` and `eu.`. The `global.` profile returned schema-valid Vietnamese `extract` output in 1.6 s. Forced tool choice **works together with** low reasoning on `evidence` (same answer; 0.9 s → 4.7 s, reasoning tokens billed as output, about 650 extra). `jp.` was refused with “account is currently being verified” | `global.` chosen; consent names processing outside Vietnam. Deployed host (P9.7, from the app container on the Lightsail instance, hosting account's app IAM user): schema-valid Vietnamese tool output without reasoning in 0.9 s and with low reasoning and forced tool choice in 3.9 s (about 340 extra output tokens) | Verified on the deployed host |
| 2 | AWS credits cover Bedrock Nova and Lightsail | Credit's applicable-services list includes Bedrock and Lightsail. Cost Explorer shows credit lines for EC2 and VPC usage; no Amazon Bedrock line has appeared yet for the earlier Nova test calls (Cost Explorer lag) | Closed by owner decision: usage can only be paid from credits; if credits run out, Bedrock calls fail and the owner decides then. The app's daily cap, kill switch and the AWS Budgets action still apply |
| 3 | Tavily finds allowlisted primary sources | 8 sample Vietnamese queries with `include_domains` (P1.5, dev key): results from ssc.gov.vn, hnx.vn, vsd.vn/vsdc.vn and issuer sites (vinamilk.com.vn, hoaphat.com.vn, fpt.com, vietcombank.com.vn including `web.` subdomains). hsx.vn rarely appears. Ranking is loose (an issuer page answered an exchange query) | Works from developer machine; deployed host P9.7 |
| 4 | The host can fetch and read those sources | Developer machine, own fetcher (P1.6); see the per-domain table below. Readable: issuer HTML pages, hnx.vn with a project CA bundle, vsdc.vn, text PDFs from ssc.gov.vn and issuers. Not readable without JavaScript: hsx.vn (single-page app) and ssc.gov.vn article pages (Oracle ADF loopback); Tavily `include_raw_content` returns full text for ssc.gov.vn pages but not for hsx.vn | Decided: ssc.gov.vn HTML read through search raw content (`read_via: search_text`); hsx.vn not supported; vsdc.vn instead of vsd.vn; subdomains match; extra CA file for hnx.vn |
| 5 | `pypdfium2` vs `pypdf` on real Vietnamese disclosure PDFs; legacy-font detection | 5 real PDFs (SSC inspection conclusion, issuer governance report, issuer annual report, two bank AGM proposals). Text equal (word-level similarity 0.998), all Unicode Vietnamese; `pypdfium2` 5–10× faster and uses `\r` line ends. One scanned PDF gave 14 characters in both libraries (correctly rejectable). A 26 MB annual report exceeds the 10 MB limit. No legacy-font (TCVN3/VNI) PDF found yet | **`pypdfium2` chosen**; legacy-font check tested with a generated fixture (P5.6); PDFium is not thread-safe (parallel extraction crashed the interpreter in a local reproduction), so extraction is serialised with a lock |
| 6 | Caddy obtains a certificate for the sslip.io hostname; a review run near the 90 s deadline finishes and polling shows it | Certificate: on the Lightsail 2 GB instance in `ap-southeast-1` (P9.5), Caddy obtained a Let's Encrypt certificate for `<static-ip>.sslip.io` at the first deploy; `/healthz` returns `ok` over HTTPS with HTTP/2, HTTP redirects to HTTPS, and the CSP header is present. Review over the public HTTPS origin (P9.7, held-out case S1 text): `POST /api/reviews` returned `202` in under 0.1 s, polling showed `done` after 24.7 s, with live search, three fetched sources and an `incomplete` report (one issuer page timed out, below). A second run with two Facts and a persuasion phrase finished `incomplete` after 30.1 s (15 polls). Per-step timeouts end natural runs well before 90 s, so a run close to the deadline was not observed on the host; slowing the instance's network to force one was not done because it would disrupt the public site. The run is owned by the server and the submit request returns `202` at once, so only short polling requests cross the proxy; the 90 s deadline path ending as `incomplete` is covered by the offline tests | Verified; near-deadline behaviour accepted from offline tests (owner decision) |
| 7 | Exact Nova 2 Lite prices for the reservation table | AWS Price List API, `ap-southeast-1`, `global` cross-region, standard tier: input 0.41 USD and output 3.39 USD per million tokens (batch and flex half price; priority 1.75×). For comparison: Nova 2 Pro 1.69 / 13.56, Nova Pro 1.08 / 4.32, Nova Lite 0.081 / 0.324 | Done |
| 8 | Google OAuth client accepts the deployed redirect URI with `openid` only, for any Google account without verification review | Existing project in the owner's organisation, Google Auth Platform with user type External, and a web OAuth client with redirect URIs for `localhost:8000`, `localhost:5173` and the deployed origin's `/api/auth/google/callback`; client JSON kept outside the repo. A sign-in with a test-user Google account completed on the deployed origin against the real client (start and callback returned 302 with no error code; one account row created). The Branding page was completed (app name refina, home page and privacy link on the deployed domain, authorised domain `sslip.io`, no logo) and the app was published: status In production. Verification Center: data access needs no verification because no sensitive or restricted scope is requested; branding is not shown to users until branding verification, which is optional. After publishing, the owner signed in on the deployed origin with a Google account that is not a test user, from a private window | Any Google account can sign in without a verification review |
| 9 | Historical closes for chosen events: obtainable, equal to official exchange closes, data rights | Exchange pages checked by hand: HOSE “Thống kê cuối ngày” shows every ticker's end-of-day prices for a chosen past date; HNX publishes daily statistics as one PDF per date. Neither site states terms for reusing the data; HOSE sells historical data packages and HNX asks to be contacted before republishing website information. P1.11 probe of the exchange endpoints used by `tools/events/check_official.py`: HOSE (VNM, FPT), HNX (SHS, PVS) and UPCOM (ACV, VEA) each returned an unadjusted closing price for 2018-11-06, 2021-11-09, 2023-11-07 and 2025-11-04 (16 of 16 for HNX/UPCOM, 8 of 8 for HOSE), about one second per request. The HNX/UPCOM request must repeat the requested date as the last search field; with the page's default date it returns no rows. The session parser also read all seven official price fields for one historical session per market. A sampled HOSE ex-rights session had a reference different from the previous close. VN-Index closes were confirmed on three sampled sessions in the dated HOSE trading bulletins. HNX-Index closes were confirmed on three sampled sessions in the public daily index PDF archive. An index is stored only when all dates in an event window are present. Rights not answered yet (P1.12) | Prices obtainable; rights to verify |

**End-to-end probe (developer machine, app IAM credential, P1 review):** search → read 3 documents → split → `evidence` → code-built excerpt.

| Case | Read via | Sentences sent | `evidence` result | Excerpt check |
| --- | --- | --- | --- | --- |
| Issuer listing approval (hoaphat.com.vn, nongnghiep.hoaphat.com.vn) | fetch | 55 | Correct supporting sentences; 6 s with low reasoning, 3.7k input tokens, about 0.004 USD | Every selected sentence is verbatim in the source; one selection used non-adjacent sentences (0, 1, 8), whose joined text is not a verbatim passage |
| Regulator sanction decision (ssc.gov.vn) | search_text | 199 | Correct decision sentences (number, date, fine). Without reasoning 1.2–2 s, 12.6k input tokens, about 0.005 USD. With low reasoning: 10 s and 29.6 s in two runs (up to 2.7k output tokens), and one run returned no tool output | Verbatim per sentence and when adjacent |

Search raw content for ssc.gov.vn contains the article body, but also navigation text and a list of titles of other SSC articles, which could be mistaken for evidence of the current page. Every non-empty ssc.gov.vn article page seen contains the end marker “Số hiệu văn bản” before that list (category pages do not, and are rejected); about 4 of 12 ssc.gov.vn results had empty raw content and are unreadable this way. Tavily documents 1 credit per basic search and lists no extra cost for `include_raw_content`; the `/usage` counter did not update during the probe, so this was not measured.

**Per-domain readability (developer machine, own fetcher unless noted):**

| Domain | Authority | Found by Tavily | Format | Readable | Notes |
| --- | --- | --- | --- | --- | --- |
| ssc.gov.vn | regulator | Yes | HTML article pages; PDF via `GET_FILE` | PDF yes; HTML no | HTML needs JavaScript (ADF loopback); Tavily raw content has the full text |
| hsx.vn | exchange | Rarely | Single-page app | No | Also empty through Tavily raw content |
| hnx.vn | exchange | Yes | HTML | Yes, with CA bundle | Server omits the intermediate certificate `GlobalSign GCC R3 EV TLS CA 2025` (available from the issuer's AIA URL) |
| vsd.vn → vsdc.vn | depository | Yes (both) | HTML | Yes on vsdc.vn | vsd.vn certificate is only valid for `*.vsdc.vn`; pages are served on vsdc.vn |
| vinamilk.com.vn | issuer | Yes | HTML (script-rendered) + PDF | PDF yes; HTML no | Investor HTML pages show only navigation without JavaScript |
| hoaphat.com.vn | issuer | Yes | HTML | Yes | |
| fpt.com | issuer | Yes | HTML | Yes | |
| vietcombank.com.vn | issuer | Yes (`www.`, `web.`) | HTML + PDF | Yes | One older PDF is scanned (no text) |

**Issuer probe for P8.3** (`eval/probe_sources.py`, 2 queries per domain, 10 results each; “readable” means at least 200 characters of mostly Vietnamese text, which does not prove the article body was found):

| Domain | Ticker | Readable / found | Notes | In allowlist |
| --- | --- | --- | --- | --- |
| hoaphat.com.vn | HPG | 10 / 10 | | Yes |
| nongnghiep.hoaphat.com.vn | HPA | 10 / 10 | | Yes (pending domain-match decision) |
| fpt.com | FPT | 10 / 10 | | Yes |
| vietcombank.com.vn | VCB | 6 / 10 | Several scanned PDFs | Yes |
| mbbank.com.vn | MBB | 9 / 10 | One 403 | Yes |
| ir.vng.com.vn | VNZ | 1 / 5 checked | Paired public probe below verified the quarterly release with the embedded article reader. Other results were not assessed. | Yes |
| vinamilk.com.vn | VNM | 10 / 10 | HTML pages may be navigation only; PDFs read well | Yes |
| vingroup.net | VIC | 9 / 10 | One 403 | Yes |
| vinhomes.vn | VHM | 8 / 10 | One 403, one scanned PDF | Yes |
| mwg.vn | MWG | 10 / 10 | | Yes |
| techcombank.com | TCB | 10 / 10 | | Yes |
| vietinbank.vn | CTG | 10 / 10 | | Yes |
| bidv.com.vn | BID | 10 / 10 | | Yes |
| vpbank.com.vn | VPB | 9 / 10 | One near-empty page | Yes |
| acb.com.vn | ACB | 10 / 10 | | Yes |
| ssi.com.vn | SSI | 10 / 10 | | Yes |
| masangroup.com | MSN | 10 / 10 | | Yes |
| pvgas.com.vn | GAS | 3 / 10 | Mostly 403 | No |
| vsdc.vn | – | 10 / 10 | | Yes (`depository`) |
| hnx.vn | – | 7 / 10 | Three English or short pages | Yes |
| ssc.gov.vn | – | 1 / 10 | Article pages mostly have empty search raw content (about 4 of 12 and 7 of 10 in two query sets); non-empty pages without the end marker are category listings, correctly rejected | Yes, with this limitation |

**Paired public search probe (F4).** Eight basic Tavily queries, one pair per issuer, used identical public keywords in each pair. The original configuration placed the preselected reference URL in the first three results for HPG. With per-entity domains, the VNG IR entry and local candidate ranking, the reference was first for HPG, MBB and VNZ. The VNM reference was absent from both five-result lists. This measures exact reference retrieval, not verdict accuracy or the relevance of alternate documents. Public result lists are recorded in `backend/tests/fixtures/search_relevance.json`.

On the VNZ quarterly release, ordinary HTML extraction returned 264 characters. Reading the configured article body from the embedded JSON returned 7,380 characters, including the gaming revenue and Zalo & AI growth figures. Only the exact IR subdomain is registered for the issuer.

**Text extraction check for P5** (`app/text/`, real pages and PDFs saved during P1 and P8):

| Input | Result |
| --- | --- |
| Basis sentences of the `fetch` evaluation cases (S1, R1, R2, B2) in trafilatura main text | 5 of 6 present. Missing: the VSDC record-date line “Ngày đăng ký cuối cùng: 10/07/2026”, which sits in a `div` label/value grid that trafilatura drops |
| VSDC notice (vsdc.vn/vi/ad/…) | trafilatura also keeps about 20 titles of other notices (“Tin cùng tổ chức”, “Tin khác”) after the body. An lxml region of the page's title, update-time and content blocks gives the full body, the grid and the update date (02/07/2026), and no other titles |
| Issuer article pages (hoaphat.com.vn, nongnghiep.hoaphat.com.vn, vietcombank.com.vn) | Body and basis sentences present, no related-article titles |
| Valid-character share of real Vietnamese PDFs (SSC decision, two issuer reports, two AGM documents) | 0.997–0.9999; the generated TCVN3 fixture is 0.933, so the 0.95 threshold separates them |
| Scanned PDF from P1 (14 characters, no letters) | Rejected as `no_text_layer` |
| pdfium hyphen marker U+FFFE | Appears for real hyphens (“01/2024/NQ-ĐHĐCĐ”) and words broken across lines (“kinh ng-hiệm”); mapped to “-”, or removed before a lower-case letter |

**Deployed host probe (P9.7,** `eval/probe_sources.py` **from the app container on the Lightsail instance, 2 queries, 10 results each):** vsdc.vn 5 found / 5 readable; hnx.vn 5 / 4, the failure being `upboard.hnx.vn` with a certificate error; ssc.gov.vn 10 / 0, all with empty search raw content (the developer machine saw 1 / 10 in P8.3); hoaphat.com.vn, fpt.com and vietcombank.com.vn returned no results for these two queries. In the deployed review, the mbbank.com.vn dividend notice timed out: that server answers HTTP/2 requests from a browser-like client quickly with `403`, and leaves HTTP/1.1 requests without a browser user agent unanswered for over 20 s, from both the developer machine and the instance, so this is a property of the source, not of the host.

If row 3 or 4 fails for every primary source, the live-check criterion (SPEC §8) is at risk: report it to the owner before building further on the review flow (SPEC §9).
