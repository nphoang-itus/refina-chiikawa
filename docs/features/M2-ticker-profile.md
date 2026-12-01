> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M2 – Ticker verification profile

**Priority:** Must · **Depends on:** M1 pipeline steps 2–5, M6

## Purpose

The user enters any Vietnamese stock ticker. The agent researches a fixed set of questions about it and returns a profile of what is sourced, what is only opinion, and what is still missing. No buy or sell recommendation.

## User flow

1. User types a ticker in the search box on **Home** (autocomplete from `tickers.csv`).
2. Waiting message and one progress row per question.
3. Profile: summary line and level switcher, one section per question, "Các thông tin chính đã có nguồn chưa?", "Nên kiểm tra thêm" and "Tin đồn đang lan truyền".
4. Each rumor is shown only together with its verdict, never as bare text.
5. Bottom: **Mô phỏng lệnh với các dữ kiện này** opens M4 with this ticker, if the ticker is tradable; otherwise "Mã này chưa có trong danh sách mô phỏng".

## Input

| Field | Rule |
| --- | --- |
| `ticker` | Uppercased, 3 alphanumeric characters (`^[A-Z0-9]{3}$`) |

- `content/tickers.csv` (`ticker, exchange, company_name, website`) is maintained by the team from the exchanges' public listings. `website` is the company's own domain, treated as tier 1 for that ticker.
- Unknown ticker → still runs with the ticker alone in queries, and shows "Mã chưa có trong danh sách của chúng tôi; kết quả có thể chưa đầy đủ".

**Data sensitivity:** *public*. Any pool may be used.

## Standard question set

Defined in `content/ticker_questions.yaml` (versioned; the version is part of the cache key).

| id | Question | Query templates (Vietnamese) | Searches | Stale after |
| --- | --- | --- | --- | --- |
| `disclosure` | What is the company's latest official disclosure? | `{ticker} công bố thông tin`, `{company} công bố thông tin mới nhất` | Targeted | 90 days |
| `earnings` | What are the latest reported earnings? | `{ticker} kết quả kinh doanh quý`, `{company} báo cáo tài chính` | Targeted, then open | 200 days |
| `events` | Are there corporate events (dividend, share issue, AGM, M&A)? | `{ticker} chia cổ tức`, `{ticker} phát hành thêm`, `{company} đại hội cổ đông` | Targeted, then open | 120 days |
| `warnings` | Is the stock under an exchange warning, control or suspension? | `{ticker} cảnh báo kiểm soát hạn chế giao dịch` | Targeted | 60 days |
| `rumors` | What rumors are circulating? | `{ticker} tin đồn`, `{company} tin đồn` | Open only | 30 days |

## Logic

For each question:

1. Search (search cache first) and fetch up to **5 pages**, tier 1 first, with the M1 fetcher rules.
2. LLM task `findings`, **one call per question**. Input: the question and the pages, each as numbered sentences (at most 4,000 characters per page). Output:

```json
{
  "findings": [
    {
      "statement": "one-sentence answer in Vietnamese",
      "label": "Fact | Opinion | Forecast",
      "citations": [ { "page": 2, "first_sentence": 5, "last_sentence": 6, "stance": "Supports | Refutes" } ]
    }
  ]
}
```

3. Code builds each citation into an evidence item exactly as M1 step 4 (excerpt from sentence ids, analyst-rating check, tier, origin group, staleness with the question's window).
4. Each **Fact** finding gets a verdict from the M1 step 5 rules over its own evidence. At most 3 Fact findings per question are kept (Confirmed first, then newest evidence).
5. Opinion and Forecast findings are listed separately without a verdict.
6. **Section status** (code):

| Status | Condition |
| --- | --- |
| Found | At least 1 Confirmed Fact finding |
| Partial | Fact findings exist but none is Confirmed |
| Not found | No Fact finding |

7. `rumors` is different, because the product must not spread unverified claims about real listed companies:
   - `findings` on the rumor pages returns up to **3** distinct rumor statements, rewritten as neutral checkable sentences.
   - Each statement is verified as a Fact claim through M1 steps 2–5 (targeted search first, tier 1 decides), in the same run. The forum or social page where it was found is kept as tier-3 context and never counts.
   - The rumor block shows each statement with its verdict and evidence, under the heading "Tin đồn đang lan truyền" and the note "FinMirror chỉ hiển thị tin đồn kèm kết quả kiểm chứng". Most will be Not enough evidence or Refuted.
   - Rumors are not counted in "Các thông tin chính đã có nguồn chưa?" and are not offered in the M4 fact picker.

**Các thông tin chính đã có nguồn chưa?** (over the 4 factual questions): all Found → `Yes`; 1–3 Found → `Partly`; none → `No`.

**Nên kiểm tra thêm:** templates per section status, for example "Chưa thấy công bố chính thức: xem trang công bố thông tin của {exchange} cho mã {ticker}".

**Explanations:** LLM task `explain` writes the summary line and one short summary per section at the user's level (M6).

## Report shape

```json
{
  "verification_id": "uuid",
  "input_type": "ticker",
  "status": "done",
  "checked_at": "ISO timestamp",
  "ticker": "XXX", "exchange": "HOSE", "company": "...", "tradable": true,
  "summary": "...",
  "sections": [
    { "question_id": "disclosure", "status": "Found", "summary": "...",
      "facts": [ { "claim_id": "uuid", "statement": "...", "verdict": "Confirmed", "evidence": [ ... ] } ],
      "opinions": [ { "statement": "...", "label": "Forecast", "evidence": [ ... ] } ] }
  ],
  "rumors": [ { "claim_id": "uuid", "statement": "...", "verdict": "Not enough evidence", "evidence": [ ... ], "found_at": { "url": "...", "domain": "..." } } ],
  "key_facts_sourced": "Partly",
  "next_checks": ["..."]
}
```

Stored in `verification.report`. Every Fact finding and every rumor is also written as a `claim` row (`question_id`, its own verdict) with `evidence` rows. M4 offers Fact findings from the 4 factual questions as pickable facts; S2 can reuse all of them.

## Caching

Key: ticker + question-set version + prompt versions. TTL `ticker_ttl_hours` (6). Shared across users; a hit gives the user their own row with a copy (as M1).

## Limits

About 16 searches and up to 37 page reads per fresh profile (the 5 questions, plus 2 targeted queries and 4 pages for each of up to 3 rumors). The search cache makes repeated profiles free within its TTL.

## API

| Method | Path | Notes |
| --- | --- | --- |
| POST | `/verifications` | `{ "ticker": "XXX" }`; same responses as M1 |
| GET | `/verifications/{id}`, `/verifications/{id}/events` | Same as M1; events carry `question_id` instead of `claim_id` |
| GET | `/tickers?q=` | Autocomplete from `tickers.csv`, with `tradable` |

## UI

- Search box with autocomplete; recent tickers.
- Progress row per question.
- Section cards: status badge (Đã có nguồn / Một phần / Chưa tìm thấy), summary, fact list with verdict badges and evidence, collapsed "Ý kiến và dự đoán" block.
- Rumor block: each rumor as a claim card with its verdict badge and collapsible evidence, plus the note above. No rumor text without a verdict.
- Key-facts panel with its explanatory note; next-step button; disclaimer.

## Edge cases

| Case | Behaviour |
| --- | --- |
| Ticker with very little coverage | Most sections Not found; next checks list the official sources to check |
| Finding is a price prediction | Labelled Forecast; target prices are never shown as numbers (filter) |
| Source contains an analyst rating ("khuyến nghị mua", target price) | Shown only as "Một báo cáo phân tích có đưa ra ý kiến" with the link |
| Ticker not in the simulator universe | Profile works; the order button is replaced by the note above |

## Acceptance tests

- [ ] Works for any ticker matching the pattern, including one not in `tickers.csv`.
- [ ] All 5 questions run; each section shows status, findings with verdicts and evidence, and Fact / Opinion / Forecast labels.
- [ ] A Fact finding backed by a single tier-2 source shows Not enough evidence, not Confirmed (unit test).
- [ ] Report has the key-facts panel and "Nên kiểm tra thêm".
- [ ] No recommendation or price target anywhere (filter test set passes on 5 live tickers).
- [ ] Every rumor in a report has a verdict from the §4.3 rules; a rumor found only on forums is Not enough evidence (unit test).
- [ ] Rumor claims never appear in the M4 fact picker.
- [ ] Confirmed facts from the profile appear in the M4 fact picker for that ticker.
