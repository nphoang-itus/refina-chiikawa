# FinMirror – Scope of Work (SPEC)

**Status:** Draft

This document defines what FinMirror must do, what it must not do, and the bar each feature is tested against. It is the top-level reference for everyone building the product.

| Document | Owns |
| --- | --- |
| `SPEC-en.md` (this file) | Scope, shared contracts, cross-cutting rules, acceptance bar. The canonical spec |
| [`SPEC-vi.md`](SPEC-vi.md) | Vietnamese translation of this file, kept in sync |
| [`features/`](features/) | One file per feature: flows, screens, data, edge cases, detailed tests |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Components, data model, agent internals, infrastructure |
| [`CHECKLIST.md`](CHECKLIST.md) | Ordered build checklist from setup to submission |

When this file and a feature file disagree, this file wins until it is updated. When this file and `SPEC-vi.md` disagree, this file wins. The demo video, slides and pitch material are prepared separately once the app works; they are not covered here.

## 1. Goal

FinMirror is an AI assistant that researches and verifies information for young first-time investors: rumors, investment invitations, facts about a Vietnamese stock, and the reasons behind an order they are about to place. Users place an order only once the information is verified.

It targets two MoMo Tech Contest topics, both primary:

- **AI Assistant:** the agent acts on the user's behalf. It plans what to check, searches, reads, cross-checks and reaches a verdict.
- **Anti-Fraud:** it checks rumors and investment invitations, and flags fraud signals.

**The submission is done when:**

- Every Must feature (M1–M9) meets its acceptance criteria in [section 7](#7-acceptance-criteria).
- The product runs on a public link and stays stable through judging.
- Judges can log in as `judge1`–`judge5` and run the sample inputs from the user guide.
- The accuracy benchmark score (x/N) is measured and published.

## 2. Users and core loop

**Target users:** students and young professionals aged 18–30 who have not invested yet or have just started.

**Core loop:**

1. The user enters a ticker, or pastes a rumor or investment invitation.
2. The agent verifies it and returns a report with evidence.
3. The user places a simulated order, picks the checked facts behind it and adds their own reasons.
4. Decision Mirror verifies those reasons. If a key claim lacks evidence or the position is too large, it holds the order.
5. The user takes a catch-up lesson aimed at the gap Mirror found.
6. The user decides again. Every check and decision is saved to their Journey.

```mermaid
flowchart LR
    IN["Ticker or rumor"] --> AG["Verification agent<br/>M1 · M2 · M3"]
    AG --> OR["Simulated order<br/>with reasons"]
    OR --> MI{"Decision Mirror<br/>M4"}
    MI -- "Reasoning checked" --> JO[("Journey<br/>M7")]
    MI -- "Hold" --> LE["Catch-up lesson<br/>M5"]
    LE --> AGAIN["Decide again"]
    AGAIN --> OR
    AGAIN -- "Place anyway / cancel" --> JO
    LV["Level (M6)"] -.-> AG
```

## 3. Scope

### 3.1 Must (in scope)

All Must features are required for submission.

| ID | Feature | Purpose | Detail |
| --- | --- | --- | --- |
| M1 | Rumor and investment-invitation verification | Verify any pasted text claim by claim and return a verdict with evidence | [features/M1-rumor-verification.md](features/M1-rumor-verification.md) |
| M2 | Ticker verification profile | Research any 3-character Vietnamese stock ticker against a standard question set | [features/M2-ticker-profile.md](features/M2-ticker-profile.md) |
| M3 | Fraud signal check | Flag fraud signals in any pasted text, even when no source is found | [features/M3-fraud-signals.md](features/M3-fraud-signals.md) |
| M4 | Simulated trading and Decision Mirror | Virtual-money orders; verify order reasons, hold orders that lack evidence or are too concentrated, tag biases | [features/M4-decision-mirror.md](features/M4-decision-mirror.md) |
| M5 | Catch-up lessons | Short lesson and 3-question quiz for the bias or gap just found; repeats of a learned gap are detected on later orders | [features/M5-catch-up-lessons.md](features/M5-catch-up-lessons.md) |
| M6 | Level check | A short quiz and a level switcher that set how reports are explained | [features/M6-level-check.md](features/M6-level-check.md) |
| M7 | Journey and progress | History of checks and decisions; evidence-backed share per order; knowledge gaps; compare two decisions | [features/M7-journey.md](features/M7-journey.md) |
| M8 | Judge-ready setup | Seeded accounts, preloaded data, reset, limits, always-on hosting | [features/M8-judge-setup.md](features/M8-judge-setup.md) |
| M9 | Accuracy benchmark | Labelled claim set and a measured accuracy score | [features/M9-accuracy-benchmark.md](features/M9-accuracy-benchmark.md) |

### 3.2 Deferred (built only after every Must passes)

| ID | Feature | Purpose | Detail |
| --- | --- | --- | --- |
| S1 | Proactive alerts | Re-check the reasons behind open positions and alert on new information. Built behind a feature flag, off by default | [features/S1-proactive-alerts.md](features/S1-proactive-alerts.md) |
| S2 | Q&A with citations | Answer questions about a ticker using only sources the agent has verified | [features/S2-cited-qa.md](features/S2-cited-qa.md) |
| D1 | Public registration | Self sign-up with email and password, plus an admin action to delete abusive accounts. Until built, only seeded accounts exist (M8) | [features/M8-judge-setup.md](features/M8-judge-setup.md#accounts) |

### 3.3 Won't (out of scope)

| ID | Item | Note |
| --- | --- | --- |
| W1 | Real-money trading through a broker | Roadmap only |
| W2 | Full Duolingo-style learning path | Replaced by M5 and M6 |
| W3 | Screenshot uploads | Avoids third-party personal data |
| W4 | Crypto, native mobile app, experienced-investor segment | Not this round |

These are also out of scope everywhere in the product:

- Buy/sell recommendations and price targets
- Real money of any kind
- Realtime stock prices
- Rumor and investment-fraud radar for fintech teams (not built)
- A preloaded news store (the agent researches the web on demand)

## 4. Shared component: the verification agent

M1, M2 and M4 (and S1, S2 if built) use one verification agent. This section is the contract they rely on. Internals are in [ARCHITECTURE.md](ARCHITECTURE.md) and [M1](features/M1-rumor-verification.md).

### 4.1 Input and output

| | Contract |
| --- | --- |
| Input | Free text (rumor, invitation, order reasons) or a ticker. A ticker expands to the M2 standard question set |
| Output | A report with a one-line plain summary, a list of claims (each with a label, verdict and evidence), "Are the key facts sourced?" and "What to check next". A ticker report groups its claims into one section per standard question |
| Claim label | `Fact` · `Opinion` · `Forecast`. Only Facts are verified; Opinions and Forecasts are labelled and not verified as facts |
| Verdict | `Confirmed` · `Refuted` · `Conflicting` · `Not enough evidence` |
| Evidence item | Link, publish date (or "date unknown"), source type (from the tier), stance (`Supports` / `Refutes`), excerpt that matches the fetched page word for word |
| Progress | Streams each step (extracting claims, searching, reading, cross-checking, concluding) to the UI as it happens |

### 4.2 Pipeline

1. **Decompose:** split the input into checkable claims, label each one Fact, Opinion or Forecast, and write 2–3 Vietnamese search queries per Fact. When the text names an organisation that asks for or manages money, add an implied Fact that it is licensed by the State Securities Commission (license check, M1).
2. **Plan:** target tier 1–2 domains first (including the company's own website when the claim names a known ticker), then the open web.
3. **Search and read:** run the search API, fetch each page (HTML or text PDF) and extract its text and publish date. Pages that need JavaScript go through a headless browser.
4. **Cross-check:** for each page the LLM picks the relevant sentences by number and marks them Supports, Refutes or Unrelated. Code builds the excerpt from the original page text, so it is verbatim by construction. Articles quoting the same origin count as one source. Evidence older than the staleness window (measured from today) is excluded from the counts and shown as context.
5. **Verdict:** apply the rules in 4.3 in code.
6. **Report:** return the verdict per claim with evidence, plus "Are the key facts sourced?" and "What to check next" naming the sources still missing.

```mermaid
flowchart TD
    IN["Input: text or ticker"] --> S1["1 · Decompose<br/>claims labelled Fact / Opinion / Forecast"]
    S1 -- "Opinion / Forecast" --> S6
    S1 -- "Fact" --> S2["2 · Plan<br/>tier 1–2 and company site first"]
    S2 --> S3["3 · Search and read<br/>HTML or PDF, publish date"]
    S3 --> S4["4 · Cross-check<br/>sentence ids + stance; code builds excerpt<br/>merge same origin · exclude stale"]
    S4 --> S5["5 · Verdict<br/>rules in code (4.3)"]
    S5 --> S6["6 · Report<br/>summary · evidence · what to check next"]
    FR["M3 fraud signal check"] -. "runs in parallel for pasted text" .-> S6
```

### 4.3 Verdict rules (in code, never decided by the LLM)

These are the starting thresholds. Tune them using the M9 benchmark.

| Verdict | Condition |
| --- | --- |
| Confirmed | At least 1 tier-1 source supports it and no tier-1 source refutes it; or, with no tier-1 evidence, at least 2 independent tier-2 sources support it and none refutes it |
| Refuted | A tier-1 source refutes it and no tier-1 source supports it; or, with no tier-1 evidence, at least 2 independent tier-2 sources refute it and none supports it |
| Conflicting | Tier-1 sources both support and refute it; or, with no tier-1 evidence, tier-2 sources both support and refute it |
| Not enough evidence | Only tier-3 sources, or no relevant source found, or a single tier-2 source |

Tier 1 decides when it is present: official disclosures outrank press reports. The exact evaluation order is in [M1](features/M1-rumor-verification.md#step-5--verdict-code-rulesverdictpy).

### 4.4 Source tiers (team-curated domain list, never scored by the LLM)

| Tier | Shown to users as | Source type | Use |
| --- | --- | --- | --- |
| 1 | Official source | State Securities Commission, HOSE, HNX, the company's own website (from the ticker list) | Enough alone to confirm or refute |
| 2 | Press | Mainstream press, broker research reports | Evidence for facts; opinions shown only as Opinion |
| 3 | Forum / social media | Forums, social media, forwarded messages, sites of unclear origin | Never counts as evidence |

The domain list lives in config. Users never see the words "tier 1/2/3".

## 5. Cross-cutting requirements

Every feature must meet these.

### 5.1 Legal guardrails

Securities investment advice is a licensed activity in Vietnam.

- No buy/sell recommendations and no price targets anywhere in AI output or UI copy. Neutral uses are allowed: the order sides "Buy (simulated)" / "Sell (simulated)" and factual phrases such as "share buyback" or "net buying".
- Two blocking layers: a system prompt that forbids recommendations, and an output filter that targets advisory phrases ("should buy", "recommend", "price target", "entry point", "take profit"…). Excerpts containing analyst ratings or price targets are not shown; the report shows the link and "An analyst report expresses an opinion".
- Order and verification screens show the disclaimer (§5.7).
- After Mirror passes an order, the label is "Reasoning checked" (§5.7), never a word meaning approved, good or safe. The UI states that a sourced fact is not a reason to trade.
- Virtual money only.

### 5.2 Evidence integrity

- Every displayed excerpt is taken from the fetched page text by code; the LLM only points to sentences.
- Tier-3 sources never count as evidence.
- Articles quoting one origin count as one source.
- Store and show only short excerpts, links and publish dates, never full articles.

### 5.3 Repeatability

- Use provider-enforced JSON schemas where supported. Otherwise, require a tool call carrying the schema and validate its arguments with Pydantic. If the fallback output fails schema validation, retry the same candidate once, subject to the same data and credit limits, then try the next eligible candidate if it still fails. Only validated output is used or cached. Do not pass sampling parameters such as `temperature`.
- Verdicts, holds and bias rules are decided in code.
- Claim results and LLM responses are cached, so the same input returns the same claims and verdicts while the cache is fresh. Hold rules are recomputed for every order from the verdicts and the user's portfolio.
- A placed order keeps its Mirror result permanently.

### 5.4 Data and privacy

- A consent screen states what is sent to the LLM providers and the search API, and that some providers process data outside Vietnam. Declining consent logs the user out.
- Text the user enters (pasted rumors, order reasons, questions), and claims derived from it, is never sent to a provider whose terms allow training on submitted content. Such providers may receive only data from ticker profiles and the benchmark.
- Stored user data: email, level, verification history, simulated-order history.
- Ticker profiles show rumors about real companies only together with their verdict, never as bare text (M2).
- Sample rumors and invitations use invented companies and tickers that match no real listed company or brand, and carry the "SIMULATED RUMOR" label (§5.7). Never invent rumors about real companies. The only exception is the M9 benchmark, whose test claims stay internal and are never shown in the product, slides or video.
- Stock prices are end-of-day reference prices from vnstock or a broker data API. The team has requested written confirmation from the data source. If the source fails or is blocked, the simulator switches to simulated prices. Every price is labelled with its source and date, or as simulated. The source and its terms are declared in the README.

### 5.5 Operations

- Per-account limits on verifications and orders; per-IP limits only on unauthenticated endpoints.
- LLM and search usage is paid for with credits only. Each credit source has a hard cap set below its real balance. When every source is used up, the product serves cached results or a "busy" message; it never incurs real charges.
- Claim results, ticker reports and search results are cached and shared across users. Health checks never spend search or LLM credit.
- Hosting is always on, with alerts when cost or errors spike.
- The LLM and the search API are called only from the backend's AI module.
- Source code, the configuration files and the domain list do not change after submission. Operational switches (kill switch, limits, provider toggles) live in environment variables or the database and are declared in the README as operations-only.

### 5.6 UX

- Vietnamese UI. Responsive from 360 px wide; works on phone and desktop.
- Agent progress is shown live: one row per claim showing its current step. For pasted text, the fraud result appears on the progress screen as soon as the keyword pass finishes (seconds), before any verdict.
- While a check runs, the page says how long it usually takes and that the result is saved in the Journey if the user leaves.
- Each report starts with a one-line plain summary and ends with a clear next step (for example "Check the ticker profile" or "Simulate an order with these facts").
- Explanations adapt to the user's level (M6); a level switcher on every report changes it instantly.

### 5.7 Key Vietnamese copy

All UI strings live in one Vietnamese copy file. These are fixed:

| Concept | Vietnamese text |
| --- | --- |
| Confirmed / Refuted / Conflicting / Not enough evidence | Đã xác nhận / Bị bác bỏ / Các nguồn mâu thuẫn / Chưa đủ bằng chứng |
| Fact / Opinion / Forecast | Dữ kiện / Ý kiến / Dự đoán |
| Tier 1 / 2 / 3 | Nguồn chính thức / Báo chí / Diễn đàn – MXH |
| Are the key facts sourced? (Yes / Partly / No) | Các thông tin chính đã có nguồn chưa? (Có / Một phần / Chưa) |
| What to check next | Nên kiểm tra thêm |
| Reasoning checked | Lý do đã được kiểm tra nguồn |
| Order held | Lệnh đang tạm giữ để bạn xem lại |
| SIMULATED RUMOR | TIN ĐỒN MÔ PHỎNG |
| Buy / Sell (order sides) | Mua (mô phỏng) / Bán (mô phỏng) |
| Disclaimer | FinMirror chỉ kiểm tra nguồn của thông tin, không đưa ra khuyến nghị mua hay bán. Mọi giao dịch trong ứng dụng dùng tiền ảo. |
| No fraud signal | Không thấy dấu hiệu lừa đảo quen thuộc. Điều này không chứng minh tin nhắn là an toàn. |
| Waiting | Việc kiểm tra thường mất 1–2 phút. Bạn có thể rời trang, kết quả sẽ được lưu trong Hành trình. |
| Busy | Hệ thống đang bận. Vui lòng thử lại sau ít phút. |
| Rate limited | Bạn đã dùng hết lượt kiểm tra trong giờ này. Vui lòng thử lại sau. |
| Price label | Giá tham khảo đóng cửa ngày {date} ({source}), chỉ dùng cho mô phỏng / Giá mô phỏng |

Never used as labels or verdicts: "được duyệt", "chấp thuận", "tốt", "an toàn", "nên mua", "nên bán", "khuyến nghị", "giá mục tiêu".

## 6. Decision Mirror rules (summary)

The full spec is in [M4](features/M4-decision-mirror.md).

- **Reasons:** facts the user picks from earlier reports keep their verdicts; free-text reasons are split into claims and verified. Every Fact in the reasons is a key claim.
- **Hold the order when any of these holds:**
  - **H1:** a key Fact is Not enough evidence, Refuted or Conflicting;
  - **H2 (buy orders only):** no key Fact is Confirmed, so the reasons are only opinions or forecasts;
  - **H3 (buy orders only):** the position after the order exceeds 30% of the portfolio value.
- **Bias catalog (fixed, in this order):** over-concentration, rumor-driven, FOMO, herd behavior, price anchoring. Biases are shown on every order, held or not.
- **After a hold:** assign one catch-up lesson (M5). The user can revise, place the order anyway, or cancel; the decision is recorded in the Journey.
- **Repeats:** every hold reason and bias is a gap mapped to a lesson. If the user already passed that lesson, Mirror marks the gap as repeated ("Bạn đã học bài này nhưng lần này vẫn mắc lại"), and the Journey shows it under knowledge gaps (M7).
- **Simulator defaults:** 100,000,000 VND virtual capital, lot size 100, tradable universe in config.

```mermaid
flowchart TD
    O["Order + picked facts + reasons"] --> D["Split free-text reasons into claims"]
    D --> V["Verify new claims<br/>via the agent, cache first"]
    V --> B["Tag biases<br/>from the fixed catalog"]
    B --> K{"H1, H2 or H3?"}
    K -- "Yes" --> H["Hold + challenge questions"]
    K -- "No" --> R["Execute · Reasoning checked"]
    H --> L["Catch-up lesson (M5)"]
    L --> U{"User choice"}
    U -- "Revise" --> O
    U -- "Place anyway" --> J[("Journey (M7)")]
    U -- "Cancel" --> J
    R --> J
```

## 7. Acceptance criteria

These are the minimum testable bar. Each feature file expands them into detailed test cases.

| ID | Acceptance criteria |
| --- | --- |
| M1 | Works on any text, with no fixed ticker list. Every shown evidence item has a link, a publish date or "date unknown", and an excerpt taken verbatim from the fetched page. Live progress shows for each claim. A text naming an organisation that asks for money gets a license check |
| M2 | Works for any 3-character stock ticker. The standard question set covers the latest disclosure, latest earnings, corporate events, exchange warnings and rumors in circulation. Each finding's verdict comes from the §4.3 rules. Every rumor shown has a verdict. The report has "Are the key facts sourced?" and "What to check next". No buy/sell recommendation anywhere |
| M3 | Every pasted text gets a fraud result, even when no source is found and when no LLM is available. Signals covered: guaranteed returns, pressure to act fast, closed groups, transfers to personal accounts, impersonating an organization. Each signal points to the sentence it was found in. The keyword result shows on the progress screen before any verdict |
| M4 | The same reasons for the same ticker, side and portfolio give the same result while the claim cache is fresh. Holds follow section 6. The post-check label is "Reasoning checked" and no forbidden word (§5.7) appears |
| M5 | Every bias and hold reason in the catalog maps to a lesson with a 3-question quiz. A lesson opened from an order says why it was assigned. A gap repeated after its lesson was passed is flagged |
| M6 | Changing the level changes the explanation in a report, while verdicts and evidence stay the same |
| M7 | Every check and decision is stored, with the evidence-backed claim share per order. At least 2 decisions can be compared on one screen. Knowledge gaps show each linked lesson as not learned, learned or repeated after learning |
| M8 | Accounts `judge1`–`judge5` exist with preloaded data and a reset button. The 1-page guide lists the sample inputs, which return pinned results instantly. Hosting is always on, with cost and request limits |
| M9 | 30–50 claims with ground-truth labels written by the team and committed before the first run, mostly about real companies. The accuracy score x/N is reported in the slides and README with per-class recall, the confusion matrix and the failure cases |
| S1 (deferred) | When enabled, at least 1 real alert can be triggered on demand |
| S2 (deferred) | Every answer has a source link to a source the agent has verified |

## 8. Deliverables

- [ ] User guide: max 1 A4 page, PDF, with the product link, 5 judge accounts and the sample inputs
- [ ] Source code `.zip` with a README that covers:
  - how to run it, the tech used, pre-existing assets and open-source libraries
  - the AI tools used, the search API and the domain list
  - data sources and the legal basis for using them
  - the operations-only switches (§5.5)
- [ ] Slides: max 10 pages, PDF (cannot be edited after submission)
- [ ] Video: max 3 minutes, MP4, recording the real running product
- [ ] The product runs reliably through judging

## 9. Open decisions

Technology choices (stack, LLM, search, price source, hosting) are decided and recorded in [ARCHITECTURE.md](ARCHITECTURE.md). Infrastructure items still to confirm are listed there.

| Decision | Options | Owner |
| --- | --- | --- |
| Team roles | One owner implements everything with several coding agents (Claude Code, Codex, Kiro), in parallel when useful. Work is split between agents per checklist item when the owner asks | Owner |
| Tier 1–2 domain list | – | |

## 10. Glossary

| Term | Meaning |
| --- | --- |
| Claim | A single checkable statement extracted from the input |
| Fact / Opinion / Forecast | Claim labels. Only Facts are verified |
| Verdict | Confirmed, Refuted, Conflicting or Not enough evidence, decided by the rules in 4.3 |
| Source tier | Trust level (1–3) from the team-curated domain list, shown to users as source type |
| Independent sources | Sources that do not quote the same origin |
| Decision Mirror | The step that verifies a simulated order's reasons before it executes |
| Hold | Mirror pauses an order and asks the user to review it; the user may still proceed |
| Catch-up lesson | A short lesson and 3-question quiz aimed at the gap Mirror just found |
| Gap | A hold reason or bias on an order, mapped to one lesson. Repeated when it appears after the user passed that lesson |
| License check | An implied Fact added to pasted text: the named organisation is licensed by the State Securities Commission |
| Reasoning checked | Label shown after Mirror finds the reasons sourced. It is not a recommendation |
| Journey | The user's saved history of checks and decisions |
| Credit pool | One LLM or search provider plus one credential, with a hard spending cap |
