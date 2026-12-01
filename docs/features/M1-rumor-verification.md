> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M1 – Rumor and investment-invitation verification

**Priority:** Must · **Depends on:** verification pipeline ([ARCHITECTURE §6](../ARCHITECTURE.md#6-verification-pipeline)), M3 (runs alongside), M6 (explanation level)

## Purpose

The user pastes any text (a rumor, a forwarded message, an investment invitation). The agent splits it into claims, searches and reads sources, and returns a verdict per claim with evidence. This file also defines the pipeline behaviour that M2, M4, S1 and S2 reuse.

## User flow

1. On **Home** (or **Verify**), the user pastes text and presses **Kiểm tra**.
2. The page shows the waiting message (SPEC §5.7) and one progress row per claim. The fraud card (M3) appears above the rows as soon as the lexicon pass finishes, marked "Kết quả sơ bộ" until the full fraud check is done.
3. The report appears: one-line summary and level switcher on top, then the fraud result (M3), one card per claim, "Các thông tin chính đã có nguồn chưa?" and "Nên kiểm tra thêm".
4. Each evidence item links to its source. If a claim names a ticker, a button "Xem hồ sơ mã {ticker}" opens M2.

## Input

| Field | Rule |
| --- | --- |
| `text` | 20–3,000 characters after trimming. Longer input is rejected with a message, never truncated silently |

**Data sensitivity:** the whole run is *user text*. Every LLM call in it (`decompose`, `evidence`, `explain`, `fraud`) uses only pools with `trains_on_input: false`.

## Pipeline behaviour

### Step 1 – Decompose (LLM task `decompose`)

Output schema:

```json
{
  "claims": [
    {
      "id": "c1",
      "text": "Công ty CP Năng lượng Lục Vân sắp được mua lại",
      "label": "Fact | Opinion | Forecast",
      "time_scope": "current | historical",
      "kind": "stated | license",
      "tickers": ["ZLV"],
      "companies": ["Công ty CP Năng lượng Lục Vân"],
      "queries": ["Năng lượng Lục Vân mua lại", "ZLV công bố thông tin sáp nhập"]
    }
  ]
}
```

- Each claim is a single checkable statement, rewritten as a standalone Vietnamese sentence.
- Every Fact claim is a key claim (`is_key = true`, set by code). Opinion and Forecast claims are never key.
- `time_scope = current` when the claim is about something happening now or soon; staleness applies only to these.
- 2–3 queries per Fact claim. Opinion and Forecast claims get no queries.
- At most **5 Fact claims are verified** (config). Extra Fact claims are listed with the note "Chưa kiểm tra (đã đạt giới hạn)".
- **License check (anti-fraud).** When the text names an organisation that asks for money, manages money or offers an investment product (a fund, investment or securities company, "sàn", "app đầu tư"), decompose adds one implied Fact per organisation: "{tổ chức} được Ủy ban Chứng khoán Nhà nước cấp phép hoạt động" with `kind = license`. At most 2 per input. License claims are verified first, inside the 5-claim limit. All other claims have `kind = stated`.
- No claims extracted → report with zero claims and the message "Không tìm thấy thông tin nào kiểm chứng được". M3 still runs.

### Step 2 – Plan (code)

- Tickers in `tickers` that exist in `content/tickers.csv` add that company's `website` domain to the tier-1 set for this claim.
- For each query, create a **targeted search** (tier 1–2 domains from `sources.yaml` plus the company website) and an **open search** (no domain filter).
- A `license` claim also searches the regulator's domains (`sources.yaml: regulator`, for example the State Securities Commission site) with the organisation name.
- All targeted searches run first. The open search for a claim runs only if its targeted searches returned fewer than 3 usable hits.
- Every search goes through the search cache ([ARCHITECTURE §7.2](../ARCHITECTURE.md#72-searchprovider)).

### Step 3 – Search, fetch and read

- `max_results = 5` per query (config).
- Drop hits from blocked domains (`sources.yaml: blocked`) and duplicate URLs.
- Fetch at most **6 pages per claim**, tier 1 first, then tier 2, then tier 3.
- Fetcher choice: PDF (`application/pdf`, ≤ 5 MB) → `PdfFetcher`; domain in `browser_allowlist` → `BrowserFetcher`; otherwise `HttpFetcher`, retrying with the browser if a tier-1 page yields under 500 characters.
- Extract main text, title and publish date. Split the text into numbered sentences with the shared splitter (never splits between digits, so "1.000.000đ" and "TP.HCM" stay whole). Pass at most 12,000 characters (the first sentences of the page) to the LLM.

### Step 4 – Cross-check (LLM task `evidence`) and validate (code)

One LLM call per (claim, page). The page is given as numbered sentences inside a delimited data block. Output schema:

```json
{ "relevant": true, "first_sentence": 14, "last_sentence": 15, "stance": "Supports | Refutes | Unrelated", "reason": "one sentence" }
```

Code then builds and checks each evidence item:

| Check | Rule | On failure |
| --- | --- | --- |
| Sentence range | Both ids exist, `first ≤ last`, at most 3 sentences | Drop; log `bad_sentence_range` |
| Excerpt | Join the sentences from the original page text. Longer than 500 characters → cut at a word boundary and add "…" | – |
| Relevance | `relevant = true` and stance is not `Unrelated` | Not shown, not counted |
| Analyst rating | Excerpt matches a rating or price-target pattern ([ARCHITECTURE §13](../ARCHITECTURE.md#13-guardrails-and-security)) | Excerpt hidden; shown as "Một báo cáo phân tích có đưa ra ý kiến" with the link; not counted |
| Tier | Registrable domain in `sources.yaml`, or the company website (tier 1); unknown = tier 3 | – |
| Origin group | Same registrable domain = same group. Excerpts with similarity ≥ 0.85 (`difflib` ratio on normalised text) = same group | – |
| Staleness | `time_scope = current` and published more than `stale_days` (default 90) before today → `stale = true` | Shown as context; not counted |
| No date | Keep; mark `date_unknown`; counts toward the verdict | – |

### Step 5 – Verdict (code, `rules/verdict.py`)

Count **independent origin groups** among non-stale evidence:

- `S1`, `R1`: tier-1 groups that support / refute
- `S2`, `R2`: tier-2 groups that support / refute
- A group with items of both stances counts once in each.
- Tier 3 is never counted.

**Evaluation order (first match wins).** Tier 1 decides when it is present, because official disclosures outrank press reports:

| # | Condition | Verdict |
| --- | --- | --- |
| 1 | `S1 ≥ 1` and `R1 ≥ 1` | Conflicting |
| 2 | `R1 ≥ 1` | Refuted |
| 3 | `S1 ≥ 1` | Confirmed |
| 4 | `S2 ≥ 1` and `R2 ≥ 1` | Conflicting |
| 5 | `S2 ≥ 2` | Confirmed |
| 6 | `R2 ≥ 2` | Refuted |
| 7 | otherwise | Not enough evidence |

When rule 2 or 3 fires while tier-2 sources disagree, the claim shows the note "Một số bài báo khác với nguồn chính thức".

Opinion and Forecast claims get no verdict; they show their label and the note "Chưa kiểm chứng: đây là ý kiến / dự đoán".

### Step 6 – Report

Built by code. The LLM task `explain` writes the one-line summary and one explanation per claim at the user's level (input: claims, verdicts, excerpts, level).

```json
{
  "verification_id": "uuid",
  "input_type": "text",
  "status": "done",
  "checked_at": "ISO timestamp",
  "summary": "LLM text at the user's level",
  "fraud": { "...": "see M3" },
  "claims": [
    {
      "id": "c1", "text": "...", "label": "Fact", "is_key": true,
      "verdict": "Not enough evidence",
      "explanation": "LLM text at the user's level",
      "notes": ["..."],
      "evidence": [
        { "url": "...", "title": "...", "domain": "...", "tier": 2, "published": "YYYY-MM-DD",
          "date_unknown": false, "stale": false, "stance": "Supports", "excerpt": "...", "origin_group": "g1" }
      ],
      "checked_sources": [ { "domain": "hsx.vn", "readable": true } ]
    }
  ],
  "key_facts_sourced": "Yes | Partly | No | None",
  "next_checks": ["..."],
  "next_steps": [ { "type": "ticker_profile", "ticker": "..." } ]
}
```

- **Các thông tin chính đã có nguồn chưa?** `Yes` if every verified key Fact is Confirmed or Refuted; `No` if none is; otherwise `Partly`; `None` when there are no Fact claims (shown as "Không có dữ kiện nào để kiểm chứng"). The UI explains that a sourced fact is not a reason to act.
- **Nên kiểm tra thêm** is generated by code from templates, for example:
  - No tier-1 evidence for a claim that names a ticker → "Xem công bố thông tin của {ticker} trên website HOSE/HNX hoặc website công ty".
  - Only stale evidence → "Tìm tin mới hơn ngày {date}".
  - Conflicting → "So sánh công bố chính thức với các bài báo được liệt kê".
- **License claims** use the normal verdict rules and get a fixed note from the copy file:
  - Not enough evidence → "Không tìm thấy {tổ chức} trong nguồn chính thức về các tổ chức được cấp phép. Hãy tự tra cứu trên website Ủy ban Chứng khoán Nhà nước trước khi chuyển tiền."
  - Confirmed → "Tổ chức này có giấy phép, nhưng điều đó không chứng minh tin nhắn do họ gửi. Kẻ lừa đảo thường mạo danh tổ chức thật."
  - The card shows the label "Kiểm tra giấy phép" so users see it was added by FinMirror, not taken from their text.
- `checked_sources` lists the domains searched and read, so "Not enough evidence" still shows the work done.
- `next_steps`: one `ticker_profile` entry per ticker named in a Fact claim.
- Every LLM text passes the recommendation filter. Labels and verdict names come from the copy file (SPEC §5.7), never from the LLM.

## Events (SSE)

| `step` | When | Extra fields |
| --- | --- | --- |
| `decompose` | Claims extracted | `claims: [{id, text, label}]` |
| `search` | A claim's searches start | `claim_id`, `queries` |
| `fetch` | Each page read | `claim_id`, `domain`, `pages_read`, `pages_total` |
| `cross_check` | A claim's evidence checked | `claim_id`, `kept` |
| `verdict` | A claim's verdict decided | `claim_id`, `verdict` |
| `fraud` | Fraud result ready: first after the lexicon pass (`stage: "quick"`), then after the LLM pass (`stage: "final"`) | `stage`, `level`, `signals` |
| `report` | Explanations being written | – |
| `done` | Report stored | – |
| `failed` / `busy` | Run ended without a report | `message` |

```json
{ "id": 12, "step": "fetch", "claim_id": "c1", "message": "Đang đọc cafef.vn", "pages_read": 3, "pages_total": 6 }
```

`message` is a short user-facing Vietnamese string. The UI keeps one row per claim showing its latest step.

## Caching

- **Input cache:** report keyed by normalised text + prompt versions; TTL `input_ttl_hours` (6). A hit creates the user's own `verification` row with a copy of the report (`source_verification_id` set) and returns `200 done`.
- **Claim cache:** verdict and evidence keyed by normalised claim text + label + prompt versions; TTL `claim_ttl_hours` (6); shared across inputs and users.
- **Explanation:** stored per level; opening a report at a level with no explanation yet runs only `explain`.
- **Pinned samples** (M8) never expire. The report shows "Kiểm tra lúc {time}" and a **Kiểm tra lại** button (`POST /verifications/{id}/recheck`) that runs a fresh check ignoring caches.

## Limits and timeouts (config defaults)

| Item | Default |
| --- | --- |
| Fact claims verified | 5 |
| Queries per claim | 2 targeted + 1 open (only if needed) |
| Results per query | 5 |
| Pages per claim | 6 |
| Page fetch timeout | 15 s (browser 25 s) |
| Whole run timeout | 150 s |

On run timeout, the verdict rules are applied to the evidence collected so far; claims with no finished page get Not enough evidence and the note "Đã dừng sớm do quá thời gian".

## API

| Method | Path | Body / response |
| --- | --- | --- |
| POST | `/verifications` | `{ "text": "..." }` → `202 { "id" }`, or `200 { "id", "status": "done" }` on cache hit |
| GET | `/verifications/{id}?level=` | Report and `status`: `running`, `done`, `failed`, `busy` |
| GET | `/verifications/{id}/events` | SSE, supports `Last-Event-ID` |
| POST | `/verifications/{id}/recheck` | Fresh run ignoring caches → new `{ "id" }` |
| POST | `/verifications/{id}/retry` | Re-runs a `failed` or `busy` verification |

Requires login and recorded consent. Users can read only their own verifications. Rate limits apply (M8).

## Data

Writes `verification`, `verification_event`, `claim`, `evidence`, `fraud_signal`, `claim_cache`, `search_cache`, `llm_cache`, `llm_calls`, `provider_usage`.

## UI

- Text area with character counter; sample chips (M8) under it.
- Waiting message and progress rows during the run; the user may leave and find the result in the Journey.
- Fraud card on the progress screen from the first `fraud` event, labelled "Kết quả sơ bộ" until `stage: "final"`.
- Summary line + level switcher (Mới bắt đầu / Cơ bản / Trung cấp).
- Claim cards: verdict badge (colour + text), label chip, explanation, notes, collapsible evidence list (source type, domain, date or "không rõ ngày", "tin cũ" marker, excerpt, link).
- "TIN ĐỒN MÔ PHỎNG" badge when the input matches a sample input.
- Next-step buttons; disclaimer at the bottom.
- `failed` / `busy` → message and a **Thử lại** button.

## Edge cases

| Case | Behaviour |
| --- | --- |
| Input in another language | Processed; queries are still Vietnamese where entities allow |
| Input is only opinions or forecasts | Claims listed with labels, no searches, `key_facts_sourced = None` |
| Search providers all unavailable | Every Fact claim → Not enough evidence; next check "Tìm kiếm tạm thời không khả dụng, vui lòng thử lại sau" |
| No LLM pool available | Cached report if any; otherwise status `busy` with the M3 lexicon result shown and the busy message (SPEC §5.7) |
| Page blocks fetching or is a scanned PDF | Skipped; listed in `checked_sources` with `readable: false` |
| Same text submitted while a run is in progress | New row for this user, linked to the running run; receives its events and result |
| Server restarts mid-run | Row marked `failed` on startup; user can retry |

## Acceptance tests

- [ ] Any pasted text works; nothing depends on a fixed ticker list.
- [ ] Every shown evidence item has a link, a publish date or "date unknown", and an excerpt that is a substring of the fetched page text (unit test on the excerpt builder; spot check on 10 live reports).
- [ ] The sentence splitter keeps "1.000.000đ", "30%." and "TP.HCM" intact (unit test).
- [ ] Verdict rules: unit tests cover all 7 rows of the evaluation order, mixed-stance groups, stale exclusion, same-origin grouping and tier-3 exclusion.
- [ ] Live progress shows each step for each claim; reconnecting with `Last-Event-ID` resumes without duplicates.
- [ ] Sample 1 (fictional company) returns Not enough evidence with the list of checked sources.
- [ ] Sample 3 (invitation from a fictional fund) gets a `license` claim with Not enough evidence and the license note; a text that names no organisation gets no `license` claim (decompose task set, M9).
- [ ] The quick fraud result reaches the progress screen before any claim verdict (SSE test).
- [ ] No recommendation wording in any report (recommendation filter test set passes, including the negative set).
- [ ] A repeated input within the TTL returns the stored report without new LLM or search calls, in a row owned by the new user.
- [ ] A user-text run never calls a pool with `trains_on_input: true` (router unit test).
