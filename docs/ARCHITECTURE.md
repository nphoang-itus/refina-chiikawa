# FinMirror – Architecture

**Status:** Draft · **Scope:** [SPEC-en.md](SPEC-en.md) · **Feature detail:** [features/](features/)

This document describes how FinMirror is built: components, deployment, the verification pipeline, provider adapters, data model and operations. What the product must do is defined in the SPEC. When this file and the SPEC disagree on behaviour, the SPEC wins.

## 1. Principles

1. **Code decides, the LLM reads.** The LLM extracts claims, points to relevant sentences, classifies stance and writes explanations. Verdicts, holds, bias rules, source tiers, excerpts and the fraud result are produced by code.
2. **The agent is a workflow, not an autonomous agent.** The steps are fixed and orchestrated in Python. The model never picks its own tools.
3. **Every external dependency sits behind an adapter.** LLM, search, page fetching and stock prices each have an interface and an ordered list of providers, swappable through config.
4. **Credits only, never real money.** Hosting runs on AWS credits. LLM and search calls draw from credit pools with hard caps. When every pool is used up, the product serves cached results instead of spending money.
5. **One small deployment.** One backend process on one instance, one database, static frontend. No queues, no microservices.
6. **Cache what was already checked.** Claims, ticker reports, search results and LLM responses are cached and shared. This is the main lever for cost, latency and repeatability.

## 2. Technology decisions

| Area | Choice | Why |
| --- | --- | --- |
| Frontend | Next.js (App Router) + TypeScript + Tailwind + shadcn/ui, **static export** | Fast UI building; no Node server needed |
| Frontend hosting | **AWS Amplify Hosting** | CDN, HTTPS, deploy-on-push; AWS credits |
| Backend | **FastAPI** (Python 3.12), one modular app, **one uvicorn worker** | Best ecosystem for LLM, scraping and data; Pydantic schemas; async SSE. One worker keeps in-process runs and event streams simple |
| Agent orchestration | Plain Python `asyncio` pipeline | Fixed steps, rules in code |
| LLM | **Credit pools behind one `LLMProvider` interface** (§7.1): Amazon Nova on Bedrock, Claude Sonnet 5.5 / Haiku 5.5 on Bedrock (once credit coverage is confirmed), Gemini on Google AI Studio, others as obtained | No real money; swap providers by config |
| Web search | **Tavily** first; **AgentCore Web Search** (`ap-northeast-1`) when Tavily's quota is used up | Tavily: documented `include_domains`, 1,000 free credits/month. AgentCore: 5,000 free queries/month on AWS credits |
| Page fetching | `httpx` + `trafilatura` for HTML, `pypdf` for text PDFs, **Playwright** for an allowlist of JavaScript-only domains | Free; raw text stays in our hands for verbatim excerpts |
| Stock prices | **End-of-day prices from vnstock or a broker data API**, falling back to a labelled **simulated price** | Real data for the simulator; never blocks on the source |
| Database | **PostgreSQL 16** in Docker on the same instance, daily `pg_dump` to S3 | Cheapest; one DB for data and caches |
| API hosting | **Amazon Lightsail, 4 GB RAM**, Docker Compose, `ap-southeast-1` | Fixed low price on credits; enough RAM for Chromium |
| Reverse proxy / TLS | **Caddy** | Automatic HTTPS, SSE-friendly |
| Auth | Email or username + password (argon2), **bearer token valid 7 days**, no refresh | Frontend and API are on different origins; simple |
| ORM / migrations | SQLAlchemy 2 (async) + Alembic | Standard |
| Scheduling | APScheduler in a `worker` container | Same codebase, no extra service |

## 3. System context

```mermaid
flowchart LR
    U["User / judge<br/>(browser)"] -->|HTTPS static files| AMP["AWS Amplify Hosting<br/>Next.js static export"]
    U -->|"HTTPS JSON + SSE<br/>Bearer token"| API

    subgraph LS["Lightsail instance · ap-southeast-1"]
        CAD["Caddy<br/>TLS, reverse proxy"] --> API["FastAPI app<br/>api container"]
        WRK["worker container<br/>scheduled jobs"]
        API --> PG[("PostgreSQL 16")]
        WRK --> PG
        API --> PW["Playwright Chromium"]
    end

    API --> BR["Bedrock pools<br/>Nova · Claude (if credit-covered)"]
    API --> GEM["AI Studio pool<br/>Gemini (public data only)"]
    API --> TAV["Tavily"]
    API -.quota used up.-> ACS["AgentCore Web Search<br/>ap-northeast-1"]
    API --> WEB["Source websites<br/>HTML and PDF"]
    WRK --> PRC["EOD price source<br/>vnstock / broker API"]
    WRK --> S3[("S3<br/>DB backups")]
```

Only the backend's AI module talks to LLM, search and price providers. The frontend never holds provider keys.

## 4. Deployment

```mermaid
flowchart TB
    subgraph A["AWS account A · production"]
        AMP["Amplify Hosting<br/>frontend"]
        subgraph LS["Lightsail instance + static IP"]
            direction LR
            C1["caddy"] --- C2["api"] --- C3["worker"] --- C4["postgres"]
        end
        S3[("S3 bucket<br/>backups")]
        BRA["Bedrock<br/>production pool"]
        ACA["AgentCore Web Search<br/>Tokyo"]
        BUD["AWS Budgets<br/>alerts + actions"]
        SSM["SSM Parameter Store<br/>secrets"]
    end
    subgraph B["AWS account B · development"]
        BRB["Bedrock<br/>dev + benchmark pool"]
    end
    DEV["Developer machines<br/>+ Kiro"] --> BRB
    GH["GitHub repo"] -->|push to main| AMP
    GH -->|"deploy script<br/>(ssh + docker compose pull/up)"| LS
```

- **Two AWS accounts, two budgets.** Production calls use account A; development and benchmark runs use account B. Each account is a separate LLM pool.
- **Separate search keys.** Production and development use different Tavily keys with their own quotas, so development never uses up the production search quota.
- **Marketplace models:** Anthropic models on Bedrock are "billed through AWS Marketplace", which the credits may not cover. Claude pools stay disabled until a test call shows the charge offset by credits in Cost Explorer.
- **Bedrock region:** from `ap-southeast-1`, Claude is reachable only through the global profiles `global.anthropic.claude-sonnet-5-5` and `global.anthropic.claude-haiku-5-5`. Global profiles may process data in any region; the consent screen says so.
- **Containers:** `caddy`, `api`, `worker`, `postgres` in `infra/docker-compose.yml`. `api` and `worker` share one image.
- **Secrets** live in SSM Parameter Store and are written to `.env` on deploy (mode 600).
- **TLS:** Caddy serves `api.<team-domain>` or an `sslip.io` hostname of the static IP.
- **Freeze after submission:** the image tag, `config/*.yaml`, `content/*` and the domain list do not change. Operational switches (§14) live in environment variables and the `ops_settings` table.

## 5. Repository layout

```text
frontend/                  Next.js app (static export)
  src/copy/vi.json         all Vietnamese UI strings (SPEC §5.7)
backend/
  app/
    api/                   HTTP routers (REST + SSE)
    auth/                  accounts, password hashing, tokens
    verification/          orchestrator, steps, report builder, sentence splitter
    rules/                 verdict.py, hold.py, bias.py
    guardrails/            recommendation filter, fraud lexicon matcher
    providers/
      llm/                 LLMProvider + Bedrock (Nova, Claude), Gemini, pool router
      search/              SearchProvider + Tavily, AgentCore, router, search cache
      fetch/               HttpFetcher, PdfFetcher, BrowserFetcher
      price/               PriceProvider + EOD source, simulated
    simulator/             cash, orders, portfolio
    learning/              level check, lessons, quizzes
    journey/               history, metrics, compare
    admin/                 reset, usage page, ops settings
    db/                    SQLAlchemy models, Alembic migrations
  config/
    sources.yaml           tier 1–2 domains, regulator domains, blocked domains, browser allowlist
    models.yaml            tasks → ordered (pool, model) candidates
    pools.yaml             credit pools: provider, credential ref, hard cap, trains_on_input
    providers.yaml         search and price provider order and quotas
    rules.yaml             verdict thresholds, staleness windows, hold thresholds, TTLs, run limits
    universe.yaml          tradable tickers for the simulator
  content/
    tickers.csv            ticker, exchange, company_name, website
    ticker_questions.yaml  M2 standard question set
    fraud_signals.yaml     M3 lexicon (strong/weak patterns) and advice
    lessons/*.yaml         M5 lessons and quizzes
    level_check.yaml       M6 questions
    challenges.yaml        M4 challenge questions
  prompts/                 versioned prompt templates
  seed/                    account fixtures, sample inputs
  scripts/                 seed_accounts.py, pin_samples.py
benchmark/                 M9 claims, runner, results
infra/                     docker-compose, Caddyfile, deploy and backup scripts
docs/
```

## 6. Verification pipeline

M1, M2 and M4 (and S1, S2 if built) call one orchestrator. Each run belongs to one `verification` row owned by the requesting user. Each step appends a `verification_event` that is streamed to the browser.

### 6.1 Steps and LLM tasks

| Step | Work | Who | LLM task | Model class |
| --- | --- | --- | --- | --- |
| 1 Decompose | Split input into claims, label Fact / Opinion / Forecast, write 2–3 Vietnamese queries per Fact; add an implied license Fact for each named organisation that asks for money (at most 2) | LLM, one call | `decompose` | Strong |
| 2 Plan | Expand a ticker into the M2 question set; build targeted (tier 1–2 + company website, regulator domains for license claims) and open searches | Code | – | – |
| 3 Search | Search router, search cache first | Search provider | – | – |
| 3 Fetch | HTML, text PDF or browser; extract text and publish date; split into numbered sentences | Fetcher + code | – | – |
| 4 Cross-check | Per (claim, page): relevant sentence ids + stance | LLM | `evidence` | Fast |
| 4 Validate | Build excerpt from sentence ids, tier lookup, origin grouping, staleness | Code | – | – |
| 5 Verdict | Apply verdict rules | Code (`rules/verdict.py`) | – | – |
| 6 Report | Plain summary and explanations at the user's level; recommendation filter | LLM + code | `explain` | Strong |
| M3 | Fraud signals on pasted text | Lexicon + LLM | `fraud` | Fast |
| M4 | Bias tags on order reasons | LLM | `bias` | Strong |
| M2 | Labelled findings per page for a ticker question; up to 3 rumor statements, each then verified as a Fact (steps 2–5) | LLM | `findings` | Fast |
| S2 | Answer from numbered stored excerpts | LLM | `answer` | Strong |

**Data sensitivity is set by the run's origin:** runs started from pasted text (M1), orders (M4) and questions (S2) are *user text*; ticker profiles (M2) and benchmark runs are *public*. Every LLM call in a user-text run goes only to pools with `trains_on_input: false`.

### 6.2 Sequence

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant A as API
    participant O as Orchestrator
    participant C as Cache (Postgres)
    participant L as LLM router
    participant S as Search router
    participant F as Fetcher
    participant R as Rules

    B->>A: POST /verifications {text | ticker}
    A->>A: create verification row for this user
    A->>C: lookup input cache
    alt cached
        C-->>A: stored report (copied into the user's row)
        A-->>B: 200 {id, status: done}
    else not cached
        A-->>B: 202 {id}
        B->>A: GET /verifications/{id}/events (SSE)
        A->>O: start task
        O->>R: fraud lexicon (pasted text)
        O-->>B: event fraud (stage quick)
        O->>L: decompose
        par fraud check
            O->>L: fraud (LLM pass), merge
            O-->>B: event fraud (stage final)
        and per Fact claim
            O->>C: claim cache
            O->>S: searches (search cache first)
            O->>F: fetch pages → numbered sentences
            O->>L: evidence (sentence ids + stance)
            O->>R: build excerpts, group, verdict
            O->>C: store claim result
        end
        O->>L: explain (user's level)
        O->>O: recommendation filter
        O->>C: store report
        O-->>B: events, then "done"
    end
```

### 6.3 Execution model

- A run is an `asyncio` task in the single `api` process. Events are written to `verification_events` and streamed over SSE; a client reconnects with `Last-Event-ID` (also on `visibilitychange`, since phones drop streams when the screen locks).
- A request whose input matches a run in progress gets its own row and receives a copy of the running run's events and result (`source_verification_id`).
- Concurrency limits (config): pipelines, LLM calls, Playwright pages, requests per domain.
- Timeouts per step and per run. On timeout, the rules are applied to the evidence collected so far.
- Status values: `running`, `done`, `failed`, `busy` (no LLM pool available). On startup, rows still `running` are marked `failed`.

### 6.4 Evidence validation (code)

- **Sentences:** the fetcher splits page text into numbered sentences (split on `.`, `!`, `?` followed by whitespace or line breaks; never between digits, so "1.000.000đ" and "TP.HCM" stay whole).
- **Excerpt:** the LLM returns a contiguous range of sentence ids (at most 3 sentences). Code joins those sentences from the original text. The excerpt is verbatim by construction; a substring assertion guards it.
- **Tier:** registrable domain looked up in `sources.yaml`, plus the company website from `tickers.csv` for tickers named in the claim. Unknown domains are tier 3.
- **Same origin:** same registrable domain, or excerpt similarity ≥ 0.85 (`difflib` on normalised text). A group with mixed stances counts once under each stance it contains.
- **Staleness:** evidence published more than the claim's window before today (`rules.yaml`) is stale: shown as context, excluded from counts. Undated evidence counts and is marked "date unknown".
- **Analyst ratings:** excerpts that contain a rating or price target are not shown (§13).
- **Untrusted content:** page text is passed as delimited data with instructions to ignore instructions inside it. The pipeline accepts only schema-validated output. Evidence selection uses sentence ids, which code checks against the original page.

### 6.5 Verdict rules

`rules/verdict.py` implements SPEC §4.3 with the evaluation order defined in [M1](features/M1-rumor-verification.md).

## 7. Provider adapters

```mermaid
flowchart LR
    T["Pipeline task"] --> LR{"LLM router<br/>models.yaml + pools.yaml"}
    LR -->|"1st candidate: enabled,<br/>under cap, allowed for the data"| P1["Pool, e.g. Bedrock Nova (acct A)"]
    LR -->|"on error or cap"| P2["Next pool, e.g. Gemini"]
    LR -->|"none left"| P4["busy → cached result or message"]

    Q["Search query"] --> SC{"Search cache"}
    SC -->|miss| SR{"Search router"}
    SR -->|"under quota"| S1["Tavily"]
    SR -->|"quota used up or error"| S2["AgentCore Web Search"]
    SR -->|"both unavailable"| S3["No results"]

    PQ["Price request"] --> PR{"Price router"}
    PR --> V1["EOD source"]
    PR -->|"fails or blocked"| V2["Last stored close"]
    PR -->|"none stored"| V3["Simulated price"]
```

### 7.1 LLMProvider and credit pools

```python
class LLMProvider(Protocol):
    name: str
    async def generate_structured(
        self, task: str, system: str, messages: list[Message],
        schema: type[BaseModel], max_tokens: int,
    ) -> LLMResult: ...   # parsed object + usage + pool/model ids
```

- **BedrockClaudeProvider:** Anthropic Python SDK, Bedrock Mantle client (`AnthropicBedrockMantle`), structured outputs (`output_config.format`).
- **BedrockNovaProvider:** `boto3` Bedrock Runtime Converse API with a forced tool call carrying the task schema and Pydantic validation of its arguments. Nova Lite supports this path.
- **GeminiProvider:** Google Gen AI SDK with a response schema.
- No sampling parameters (`temperature` etc.) are exposed.

**Pools** (`config/pools.yaml`): `id`, `provider`, `credential_ref` (SSM name), `models`, `hard_cap_usd`, `trains_on_input`, `region`, `enabled`. Set `hard_cap_usd` to at most 70% of the pool's real credit balance; an AWS Budgets action is the second guard on AWS pools.

**Router:** `models.yaml` lists, per task, an ordered list of `(pool, model)` candidates. The router tries them in order and skips a candidate that is disabled, over its cap, or not allowed for the run's data sensitivity. All responses pass local Pydantic validation before use or caching. If a candidate uses the forced tool fallback and returns an invalid payload, the router retries it once while it remains eligible and under its cap. An invalid retry response, throttling, a server error or a refusal moves the router to the next eligible candidate. An invalid response from a provider with native schema enforcement also moves directly to the next candidate. When none is left, the router raises `NoCreditAvailable`, and the run ends with status `busy`.

**Accounting:** every call, including validation retries, writes an `llm_calls` row (task, pool, model, tokens, estimated cost from a price table in config, latency). Pool spend = sum of rows.

**Response cache:** keyed by `sha256(model + prompt version + rendered input)`. Benchmark reruns reuse responses and spend no credit.

### 7.2 SearchProvider

```python
class SearchProvider(Protocol):
    name: str
    async def search(self, query: str, include_domains: list[str] | None,
                     max_results: int) -> list[SearchHit]: ...
```

- **Search cache:** results keyed by `sha256(query + sorted domains + max_results)`, TTL `search_ttl_hours` (default 12). Benchmark and repeated claims reuse it.
- **Tavily (first):** `include_domains` (hard filter, up to 300), basic search (1 credit). `published_date` is unreliable; the fetcher extracts dates itself.
- **AgentCoreWebSearch (second):** called in `ap-northeast-1` when Tavily's monthly quota is used up or Tavily errors. Built when needed; a short spike confirms its request format and whether it filters domains (otherwise the adapter adds `site:` operators).
- **Router:** monthly counters in `provider_usage`; quotas default to each provider's free allowance.

### 7.3 Fetcher

- **HttpFetcher:** `httpx` (timeout, size limit, per-domain rate limit), `trafilatura` for text and publish date, `htmldate` as fallback.
- **PdfFetcher:** for `application/pdf` up to 5 MB; `pypdf` text extraction; scanned PDFs (no text) are skipped and logged. Verify the publication date against the disclosure page when available. PDF file timestamps are weaker signals than the posting date. Return an unknown date when no credible publication date is available.
- **BrowserFetcher:** Playwright, only for domains in `sources.yaml: browser_allowlist` (for example HOSE and SSC pages that render with JavaScript), or when HTML extraction returns under 500 characters on a tier-1 domain. At most 2 pages at once.
- Full page text stays in memory for the current run only.

### 7.4 PriceProvider

- **EodPriceProvider (default):** the worker fetches end-of-day closes for `universe.yaml` once per trading day from vnstock or a broker data API, and stores them in `prices` with source and date.
- **Fallbacks:** the last stored close (shown with its date); if a ticker has none, a simulated price seeded from a plausible base price in `universe.yaml`, with a small daily random walk, labelled "Giá mô phỏng".
- Switching to simulated prices for all tickers is an ops toggle (`price_source = simulated`).
- No realtime prices. The README declares the source, its terms and the confirmation request.

## 8. Caching

| Cache | Key | Content | TTL |
| --- | --- | --- | --- |
| Input | normalised text or ticker + question-set version + prompt versions | Report (verdict part) | `input_ttl_hours` (6) |
| Explanation | report id + level | `explain` output | Same as the report |
| Claim | normalised claim + label + prompt versions | Verdict and evidence | `claim_ttl_hours` (6) |
| Search | query + domains + max results | Search hits | `search_ttl_hours` (12) |
| LLM response | model + prompt version + rendered input | Structured output | 30 days |
| Price | ticker + date | Close + source | Until the next trading day |

- **Pinned entries:** the sample inputs (M8) are pinned: they never expire, and the report shows "Kiểm tra lúc {time}" with a "Kiểm tra lại" button that runs a fresh check.
- Mirror results are not cached as a whole. Facts come from the claim cache; hold rules are computed for every order.
- A cache hit spends no credit, which keeps the product usable when pools run low.

## 9. Decision Mirror

```mermaid
flowchart LR
    O["POST /orders<br/>ticker, side, qty,<br/>picked facts, reasons"] --> V["Validate order"]
    V --> PIPE["Verify free-text reasons<br/>(claim cache first)"]
    PIPE --> BIAS["Bias rules<br/>rules/bias.py"]
    BIAS --> HOLD["Hold rules H1–H3<br/>rules/hold.py"]
    HOLD --> ST{"hold?"}
    ST -- no --> EX["Execute · Reasoning checked"]
    ST -- yes --> H["Status held + lesson"]
```

- Picked facts carry their claim id and verdict from an earlier report; they are not re-searched.
- Bias tagging is rule-based for over-concentration and LLM-assisted for textual biases; each textual tag must cite a phrase that exists in the reasons.
- Lessons are static content mapped to biases and hold reasons.

## 10. Data model

```mermaid
erDiagram
    USER ||--o| LEVEL_PROFILE : has
    USER ||--o{ VERIFICATION : requests
    VERIFICATION ||--o{ VERIFICATION_EVENT : streams
    VERIFICATION ||--o{ CLAIM : contains
    CLAIM ||--o{ EVIDENCE : supported_by
    VERIFICATION ||--o{ FRAUD_SIGNAL : flags
    USER ||--|| ACCOUNT : owns
    ACCOUNT ||--o{ POSITION : holds
    USER ||--o{ ORDER : places
    ORDER ||--o| VERIFICATION : mirrored_by
    ORDER ||--o{ ORDER_BIAS : tagged
    USER ||--o{ QUIZ_ATTEMPT : takes

    USER {
        uuid id
        text email
        text username
        text password_hash
        text role
        timestamptz consent_at
        timestamptz created_at
    }
    LEVEL_PROFILE {
        uuid user_id
        text level
        int score
        jsonb answers
        timestamptz updated_at
    }
    VERIFICATION {
        uuid id
        uuid user_id
        text input_type
        text input
        text ticker
        text status
        text cache_key
        uuid source_verification_id
        bool pinned
        jsonb report
        timestamptz created_at
    }
    VERIFICATION_EVENT {
        bigint id
        uuid verification_id
        text step
        jsonb payload
        timestamptz created_at
    }
    CLAIM {
        uuid id
        uuid verification_id
        text text
        text label
        text kind
        bool is_key
        text time_scope
        text_array tickers
        text verdict
        text question_id
        text cache_key
    }
    EVIDENCE {
        uuid id
        uuid claim_id
        text url
        text title
        text domain
        int tier
        date published
        bool date_unknown
        text excerpt
        text stance
        text origin_group
        bool stale
    }
    FRAUD_SIGNAL {
        uuid id
        uuid verification_id
        text signal
        int sentence_index
        text sentence
        text matched_text
        text source
    }
    ACCOUNT {
        uuid user_id
        numeric cash
        numeric initial_capital
    }
    POSITION {
        uuid user_id
        text ticker
        numeric qty
        numeric avg_price
    }
    ORDER {
        uuid id
        uuid user_id
        text ticker
        text side
        numeric qty
        numeric price
        text reasons
        jsonb picked_claim_ids
        uuid verification_id
        text status
        text_array hold_reasons
        text lesson_id
        jsonb mirror_result "includes gaps with repeat_after_lesson"
        uuid revised_from
        numeric evidence_share
        timestamptz created_at
    }
    ORDER_BIAS {
        uuid order_id
        text bias
        text trigger_phrase
    }
    QUIZ_ATTEMPT {
        uuid id
        uuid user_id
        text lesson_id
        uuid order_id
        int score
        jsonb answers
        timestamptz created_at
    }
```

- `USER.role`: `user`, `judge`, `tester`, `demo`, `admin`.
- `VERIFICATION.input_type`: `text` (M1), `ticker` (M2), `order` (M4 Mirror run).
- `CLAIM.kind`: `stated` (written in the input) or `license` (implied license check, [M1](features/M1-rumor-verification.md#step-1--decompose-llm-task-decompose)). M2 rumors are claims with `question_id = rumors`.
- Lessons are files (`content/lessons/`); `lesson_id` references a file id.
- Supporting tables: `claim_cache`, `search_cache`, `llm_cache`, `llm_calls`, `provider_usage`, `prices`, `rate_limits`, `ops_settings`, `seed_fixture`. Deferred features add `alert` (S1) and `qa_log` (S2).

## 11. API surface

| Method | Path | Feature | Notes |
| --- | --- | --- | --- |
| POST | `/auth/login` | – | `{login, password}` (email or username) → token (7 days) |
| POST | `/auth/logout` | – | Client drops the token; server records it |
| GET | `/me` | – | Email, role, level, consent status |
| POST | `/consent` | – | `{accepted: true}`; `false` logs out |
| GET, POST | `/level-check` | M6 | Questions; submit answers |
| PUT | `/me/level` | M6 | Set level directly (level switcher) |
| POST | `/verifications` | M1, M2 | `{text}` or `{ticker}` → `202 {id}` or `200 {id, status: done}` |
| GET | `/verifications/{id}` | M1, M2, M4 | Report and status; `?level=` returns that level's explanation |
| GET | `/verifications/{id}/events` | M1, M2, M4 | SSE with `Last-Event-ID` |
| POST | `/verifications/{id}/recheck` | M1, M2 | New run that ignores caches (used by "Kiểm tra lại") |
| POST | `/verifications/{id}/retry` | M1, M2 | Re-run a `failed` or `busy` verification |
| GET | `/tickers?q=` | M2, M4 | Autocomplete; includes `tradable` flag |
| GET | `/facts?ticker=` | M4 | User's checked Fact claims for a ticker (for picking) |
| GET | `/universe` | M4 | Tradable tickers with price and label |
| GET | `/portfolio` | M4 | Cash, positions, values |
| POST | `/orders` | M4 | `202 {order_id, verification_id}`; status `checking` |
| GET | `/orders`, `/orders/{id}` | M4, M7 | History; order with Mirror result |
| POST | `/orders/{id}/decision` | M4 | `revise`, `place_anyway`, `cancel` |
| POST | `/orders/{id}/retry` | M4 | Re-run Mirror for a `failed` order |
| GET | `/lessons`, `/lessons/{id}?order_id=` | M5 | No answer keys; with `order_id`, the "Vì sao bạn nhận bài này" lines |
| POST | `/lessons/{id}/quiz` | M5 | Graded server-side |
| GET | `/journey`, `/journey/metrics`, `/journey/compare?a=&b=` | M7 | Own data only; metrics include knowledge gaps |
| POST | `/accounts/me/reset` | M8 | Judge, tester and demo roles only |
| GET | `/admin/usage` | M8 | Admin role: spend per pool, search quota, error counts |
| PUT | `/admin/ops` | M8 | Admin role: ops toggles |
| GET | `/healthz` | M8 | DB and config only; spends no credit |

Deferred: `/alerts` (S1), `/tickers/{ticker}/ask` (S2), `/auth/register` and admin account deletion (D1).

## 12. Frontend

**Pages:** login · consent · level quiz · home · verify (rumor) · ticker profile · trade (order + Mirror) · lesson · journey (timeline, compare) · admin usage (admin only).

**First run:** login → consent → level quiz (skippable) → home with a 3-step "How FinMirror works" card.

**Home:** text box "Dán tin đồn hoặc lời mời đầu tư", ticker search, sample chips (each chip on the page that fits it), recent checks.

**Report pages (M1, M2):**
- One-line summary at the top; level switcher (3 options) next to it.
- Progress: one row per claim or question showing its current step, plus the waiting message (SPEC §5.7).
- Claim cards: verdict badge, label chip, explanation, collapsible evidence (source type, domain, date or "không rõ ngày", stale marker, excerpt, link).
- Next-step buttons: M1 → "Xem hồ sơ mã {ticker}" when the claim names a ticker; M2 → "Mô phỏng lệnh với các dữ kiện này" (only for tradable tickers, otherwise "Mã này chưa có trong danh sách mô phỏng").

**Trade page:** ticker, side buttons "Mua (mô phỏng)" / "Bán (mô phỏng)", quantity with live value and % of portfolio, checklist of the user's checked facts for the ticker, free-text reasons, Mirror result, decision buttons.

**Empty states:** no checks yet → sample chips; no positions → "Bạn chưa có cổ phiếu nào"; no orders to compare → explanation of how compare works.

**Mobile:** single column; compare view stacks the two orders vertically.

**Data:** TanStack Query; a streaming hook reads SSE with `fetch` (to send the bearer token) and reconnects with `Last-Event-ID`. All strings from `src/copy/vi.json`.

## 13. Guardrails and security

| Concern | Mechanism |
| --- | --- |
| Investment advice | System prompts forbid recommendations. `guardrails/recommendation_filter.py` scans all LLM text shown to users for advisory constructs (nên mua/bán, khuyến nghị, giá mục tiêu, điểm mua, chốt lời, cắt lỗ, khả năng tăng giá x%…). A hit triggers one regeneration with a stricter instruction, then a neutral template. A negative test set ("mua lại cổ phiếu quỹ", "khối ngoại mua ròng", "bán ra") must pass unfiltered |
| Analyst ratings in sources | Excerpts matching rating or target patterns are hidden; the claim shows the link and "Một báo cáo phân tích có đưa ra ý kiến" |
| Fabricated evidence | Excerpts built from sentence ids (§6.4); tier from config only |
| Prompt injection | Delimited data, schema-validated outputs, code decides outcomes |
| Abuse and cost | Per-account limits; per-IP limits on unauthenticated endpoints only; pool hard caps; kill switch; AWS Budgets alerts and actions |
| Accounts | Seeded accounts only until D1; passwords are readable passphrases; argon2 hashes |
| Secrets | SSM → `.env` (mode 600); none in the frontend |
| CORS | Only the Amplify domain |
| Privacy | Store email, level, history only; consent lists providers and data location; user-text runs never use `trains_on_input` pools |

## 14. Operations

- **Ops toggles** (`ops_settings` table, admin page, also overridable by env): `ai_enabled` (kill switch), `search_enabled`, `price_source` (`eod` or `simulated`), `alerts_enabled` (S1), rate-limit values, per-pool `enabled`. Declared in the README as operations-only.
- **Health:** `/healthz` checks the DB and config, spends no credit, and is polled by an external uptime monitor. A daily worker job logs in as `judge1`, opens a pinned sample report and makes one search with a pinned query (served from the search cache) to confirm the path works.
- **Alerts:** email via SNS when the API is down, errors spike, a pool passes 80% of its cap, or the search quota passes 80%.
- **Logs:** structured JSON, one run id per verification.
- **Backups:** daily `pg_dump` to S3; Lightsail snapshot before each deploy.
- **Scheduled jobs:** EOD price refresh, cache cleanup, backup, daily judge check. S1 job only when `alerts_enabled`.
- **Accounts and samples (M8):** `scripts/seed_accounts.py` creates the seeded accounts; `scripts/pin_samples.py` runs the sample inputs through the real pipeline and pins the results.
- **Benchmark (M9):** `benchmark/run.py` against account B pools and the development search key.

## 15. Open items

| Item | What to confirm |
| --- | --- |
| Claude credit coverage | One test call per account; Cost Explorer shows the Marketplace charge offset by credits. Until then Claude pools stay disabled. Result on the production account: Haiku 5.5 and Sonnet 5.5 through the global profiles return `AccessDeniedException` ("not available for this account"), so Claude pools stay `enabled: false`. Re-test on the development account |
| Nova credit coverage and quality | Test call credit-covered; Vietnamese quality per task on M9 |
| Other credit sources | Decided: Nova (user text and public data) and Gemini (public data only) for now. No other source yet. If every pool runs out, look for free student or credit programmes with no training on input, or a self-hosted model; any new source needs the owner's approval |
| Price source | Written reply from vnstock (support@vnstocks.com) or the broker; which upstream source and key the team uses. Note: the `vnstock` package is no longer on PyPI (404), so 1.6 must pick an install path or call the upstream API directly |
| Ticker list source | `content/tickers.csv` was built once from the Vietcap public price-board symbol list (`backend/scripts/build_tickers.py`, run by the owner), not from the exchanges' own files. Websites are filled only for the 20 universe tickers and must be checked by hand. Re-run the script to refresh |
| Unverified config values | Bedrock prices in `models.yaml` (verify before 5.6); `base_price` in `universe.yaml` (rough); `gemini-3.8-flash` returned 503 when tested, so only `gemini-3.5-flash-lite` is confirmed |
| AgentCore Web Search | Spike when Tavily quota runs short: API operation, response fields, domain filtering |
| `congbothongtin.ssc.gov.vn` | Local DNS resolution failed in both HTTP and Chromium (1.1). Retry the home and disclosure detail from Lightsail before deciding on browser routing |
| API hostname | Decided: an `sslip.io` hostname of the Lightsail static IP (no paid domain). The exact name is set once the static IP exists (3.8) |


### Phase 1 feasibility results

#### 1.1 HTML fetching

Tested public pages with `httpx` 0.29.0 and `trafilatura` 2.4.0. CafeF and Vietstock were the two most visited Vietnamese financial news sites in the [Semrush Vietnam finance ranking](https://www.semrush.com/trending-websites/vn/finance) at the time of the test.

| Source | Home result | Detail result | Browser decision |
| --- | --- | --- | --- |
| [HOSE](https://www.hsx.vn/) | HTTP 200, 51 characters of application shell. Chromium rendered the site | [DPM disclosure](https://www.hsx.vn/vi/tin-tuc/dpm-cong-bo-thong-tin-bctc-hn-va-rieng-nam-2025-da-kiem-toan/2447113): HTTP 200, 51 characters. Chromium exposed 1,167 characters, the posting date and a PDF link | `www.hsx.vn` is in the browser allowlist |
| [HNX](https://hnx.vn/) | HTTP 200, 5,716 characters with the macOS trust store | [Record date notice](https://hnx.vn/vi-vn/m-tin-tuc-hnx/tintuc-629067-1.html): HTTP 200, 774 characters and the posting date with the same trust store | No browser needed for the tested pages. The default Python CA bundle on the test host failed TLS validation. Check the trust chain from the deployment image before enabling this source |
| [SSC](https://ssc.gov.vn/) | HTTP 200, 2,863 characters | [Disclosure consultation](https://ssc.gov.vn/webcenter/portal/ubck/pages_r/l/chitit?dDocName=APPSSCGOVVN1620171904): HTTP 200, 2,306 characters and the posting date | No browser needed for the tested pages |
| [SSC disclosure portal](https://congbothongtin.ssc.gov.vn/) | DNS failure in both HTTP and Chromium | No detail URL could be reached from this host | Unverified. Retry from Lightsail |
| [CafeF](https://cafef.vn/) | HTTP 200, 1,916 characters | [TIP disclosure](https://cafef.vn/du-lieu/tip-2962511/tip-nghi-quyet-hdqt-so-17-ngay-24082026.chn): HTTP 200, 193 characters, posting date and PDF link | No browser needed. The attachment carries the detailed disclosure |
| [Vietstock](https://vietstock.vn/) | HTTP 200, 5,369 characters | [BID dividend coverage](https://vietstock.vn/2026/11/bidv-sap-phat-hanh-gan-14-ty-cp-tra-co-tuc-von-dieu-le-tien-sat-moc-92000-ty-738-1518478.htm): HTTP 200, 1,556 characters | No browser needed for article text. The extractor returned a date in 2002 for a 2026 article. Cross-check against the visible posting date or article metadata |

The browser allowlist contains `www.hsx.vn`. Keep HNX and the SSC disclosure portal out of the explicit list pending deployment verification. A successful HTTP status does not establish that the response contains the disclosure body.

#### 1.2 PDF text and dates

All three public PDFs were within the 5 MiB limit. Extraction used `pypdf` 7.2.0. The first pages were rendered to verify the dates and check text layer quality.

| PDF | Pages with extractable text | Dates and limitations |
| --- | --- | --- |
| [DPM audited results disclosure](https://staticfile.hsx.vn/Uploads/UploadDocuments/2447113/20260325%20-%20DPM%20-%20806-PBHC-TCKT%20-%20cong%20bo%20thong%20tin%20bao%20cao%20tai%20chinh%202025%20sau%20kiem%20toan.pdf) | 2/2, with damaged Vietnamese characters in parts of the text layer | The document shows 25 March 2026, and PDF creation metadata agrees. The HOSE detail page was posted on 26 March 2026 |
| [TIP interim dividend disclosure](https://cafefnew.mediacdn.vn/download/240826/tip-nghi-quyet-h-qt-so-17-ngay-24-08-2026-0.pdf?v=1787568862582) | 0/3. Each page contains an image | The first page and CafeF detail give 24 August 2026. The PDF modification date agrees after conversion to Vietnam time. Skip the PDF as evidence under the current no-OCR rule |
| [HOSE decision 737/QĐ-SGDHCM](https://staticfile.hsx.vn/Uploads/UploadDocuments/2500742/20260929_QD737_SGDHCM_QTCS%20VNINDEX.pdf) | 6/6, with damaged Vietnamese characters on the first page and in parts of the text | The document shows 29 September 2026, and PDF creation and modification metadata agree |

PDF file timestamps can differ from the disclosure posting date. Use a verified posting date when available. Non-empty text can still contain extraction errors, so inspect text quality before using it for excerpts.

#### 1.3 Tavily comparison

Ran 10 Vietnamese queries twice using the Tavily development key. Each request used [basic search](https://docs.tavily.com/documentation/api-reference/endpoint/search) with five hits, automatic parameters disabled and no retries. The restricted run used all 30 tier 1 and tier 2 domains from `sources.yaml` at commit `7587ca1`. Both modes used the same fixed classification, without per-ticker issuer domains. Counts include repeated coverage and hits that the production pipeline would later block or drop. Tavily reported one credit for each of the 20 successful calls.

| Query | Open tier 1 / 2 | Restricted tier 1 / 2 | Relevance observed in titles and snippets |
| --- | --- | --- | --- |
| FPT kết quả kinh doanh quý 3 năm 2026 | 0 / 0 | 0 / 5 | Restricted search returned the exact quarterly report via Vietstock. Open search found a summary and repeated investment commentary |
| VCB báo cáo tài chính hợp nhất quý 3 năm 2026 | 0 / 1 | 0 / 5 | Restricted search found the requested period on Vietstock. Open search surfaced a Studocu copy and a Facebook hit |
| MWG nghị quyết đại hội đồng cổ đông thường niên 2026 phương án cổ tức | 0 / 2 | 0 / 5 | Both found related coverage. Restricted search also returned a Vietstock-hosted company document |
| DPM công bố báo cáo tài chính năm 2025 sau kiểm toán | 0 / 3 | 0 / 5 | Open search returned the exact notice via CafeF. Restricted results were on other periods or topics |
| TIP nghị quyết Hội đồng quản trị 24/08/2026 tạm ứng cổ tức | 0 / 2 | 0 / 5 | Open results pointed to the requested event. Restricted results mainly covered other issuers or general dividend topics |
| HOSE thông báo niêm yết thay đổi niêm yết cổ phiếu SHI tháng 8 2025 | 0 / 3 | 0 / 5 | Open search found the matching CafeF notice. Restricted results included margin and quotation pages |
| HNX danh sách chứng khoán bị đình chỉ giao dịch ECI tháng 11 2026 | 1 / 3 | 0 / 5 | Only open search surfaced an HNX disclosure snippet naming ECI and the suspension |
| Ủy ban Chứng khoán Nhà nước giấy phép hoạt động Công ty Quản lý Quỹ Vietcombank VCBF | 0 / 1 | 4 / 1 | Restricted search found an SSC notice about the company license. Other SSC hits concerned individual funds |
| VNM ngày đăng ký cuối cùng trả cổ tức bằng tiền năm 2025 | 0 / 1 | 1 / 4 | Both found matching press coverage. The restricted tier 1 result concerned another issuer |
| HOSE Quyết định 737/QĐ-SGDHCM quy tắc chỉ số VNINDEX tháng 9 2026 | 0 / 3 | 0 / 5 | Open search found the exact decision referenced in a notice. Restricted results included general coverage and unrelated decisions |
| **Total** | **1 / 19** | **5 / 45** | **20/50 (40%)** open and **50/50 (100%)** restricted hits were tier 1 or 2 |

The restricted search raised the share of hits from configured sources. It returned five hits even for queries where none of the five addressed the requested disclosure. This supports the existing M1 rule to trigger open search based on usable hits rather than returned URLs. The trial reviewed titles and snippets. It did not validate evidence from the full pages or count independent origins.

#### 1.4 Structured evidence output

`gemini-free` passed one live test with the configured evidence model, `gemini-3.5-flash-lite`. The request used [Gemini structured output](https://aistudio.google.com/docs/structured-output) with the five fields from the M1 evidence schema and no sampling parameters. Input consisted of numbered sentences from the public [SSC consultation notice](https://ssc.gov.vn/webcenter/portal/ubck/pages_r/l/chitit?dDocName=APPSSCGOVVN1620171904) and a claim about its feedback deadline.

The response contained all five fields with the expected types and returned `relevant: true`, `stance: Supports` and sentence range 5–5. Code recovered a 118-character substring containing the stated deadline. The Vietnamese explanation matched the source. The call took 1.87 seconds and the API reported 1,117 total tokens. This was a single supporting case. Model clearance still requires M9.

The configured model for both Nova pools, `apac.amazon.nova-lite-v1:0`, was tested on their current shared AWS account and region using the default CLI identity. This checks model behavior for the shared route. The two pool credential references need separate verification when provisioned.

| Converse mode | Result |
| --- | --- |
| Native JSON Schema via `outputConfig` | Bedrock returned `ValidationException`. Nova Lite does not support this field, consistent with the [AWS model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-lite.html) |
| Forced tool with `strict: true` | Bedrock returned `ValidationException`. Nova Lite does not support strict tool validation |
| Forced tool with local validation | All five fields passed local checks. Nova chose 3–5, a 466-character source span containing the correct deadline, and returned `Supports`. Its reason was generic and in English. Bedrock reported 2,098 total tokens and 591 ms model latency |

The agreed Nova path is a forced tool call with Pydantic validation and one eligible retry before fallback, as defined in SPEC §5.3 and ARCHITECTURE §7.1. Vietnamese explanation quality still needs review in M9. The test ran on the owner's provisional credit assumption. Checklist 0.5 still requires a matching credit offset in Cost Explorer. The Claude pool is disabled.

#### 1.5 Sentence splitter

Tested a throwaway splitter on 10 public HTML pages. The set included two HNX notices, two SSC pages, four CafeF pages and two Vietstock articles. The canonical `hnx.vn` route replaced an HNX alias with a TLS name mismatch. TLS verification stayed enabled.

| Sample group | Pages | Segments | Dotted or comma-separated numbers | `TP.HCM` occurrences | List markers |
| --- | --- | --- | --- | --- | --- |
| HNX | 2 | 20 | 0 | 3 | 7 |
| SSC | 2 | 32 | 2 | 0 | 16 |
| CafeF | 4 | 541 | 44 | 7 | 0 |
| Vietstock | 2 | 45 | 27 | 0 | 2 |
| **Total** | **10** | **638** | **73** | **10** | **25** |

The prototype split on sentence-ending punctuation followed by whitespace and on line breaks. It kept common abbreviations and numbered list markers together, preserved all observed numeric tokens and `TP.HCM` occurrences, and retained the original text offsets for multi-sentence excerpts. The source set included the [HNX record date notice](https://hnx.vn/vi-vn/m-tin-tuc-hnx/tintuc-629067-1.html), [HNX ECM notice](https://hnx.vn/vi-vn/m-tin-tuc-hnx/tintuc-60023904-1.html), [SSC consultation](https://ssc.gov.vn/webcenter/portal/ubck/pages_r/l/chitit?dDocName=APPSSCGOVVN1620171904), [SSC filings guidance](https://ssc.gov.vn/webcenter/portal/cbtt), [CafeF TIP](https://cafef.vn/du-lieu/tip-2962511/tip-nghi-quyet-hdqt-so-17-ngay-24082026.chn), [CafeF PVP](https://cafef.vn/du-lieu/tin-doanh-nghiep/pvp/event.chn), [CafeF GDT](https://cafef.vn/du-lieu/tin-doanh-nghiep/gdt/event.chn), [CafeF DTD](https://cafef.vn/du-lieu/tin-doanh-nghiep/dtd/Event.chn), [Vietstock BID](https://vietstock.vn/2026/11/bidv-sap-phat-hanh-gan-14-ty-cp-tra-co-tuc-von-dieu-le-tien-sat-moc-92000-ty-738-1518478.htm), and [Vietstock dividend calendar](https://vietstock.vn/2026/11/tuan-3011-0412-co-tuc-nho-giot-cao-nhat-32-738-1518888.htm).

A separate controlled case passed for `1.000.000đ.`, `30%.`, `TP.HCM`, and unordered and numbered lists. The CafeF ticker event pages included unrelated headline fragments in the extracted text. The counts include this page furniture and do not measure semantic segmentation accuracy. Number sentences only after extracting the main content.

#### 1.6 End-of-day prices

Blocked on checklist 0.10 and deferred from the Phase 1 exit check. Use the simulated price path while the source is pending. Direct access to Vietcap historical prices is a candidate for the trial. The owner will contact vnstock, then confirm the upstream and access terms before enabling real prices for the Phase 10 simulator. The spike must fetch end-of-day closes for three tickers and record the source, trading date, field and price unit for each.
