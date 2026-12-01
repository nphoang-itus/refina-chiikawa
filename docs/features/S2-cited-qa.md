> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# S2 – Q&A with citations

**Priority:** Deferred (build only after every Must passes) · **Depends on:** M2 evidence

## Purpose

The user asks a question about a ticker. The answer uses only evidence the agent has already verified for that ticker, and every sentence cites its source.

## Flow

1. On a ticker profile (M2), the user types a question (10–300 characters).
2. Backend collects the ticker's stored evidence: non-stale tier 1–2 evidence of Confirmed Fact claims for that ticker within the TTL, at most 30 excerpts, newest first.
3. If there is no evidence → answer "Chưa có nguồn đã kiểm chứng nào cho mã này. Hãy xem hồ sơ mã trước." with a button to start M2. No LLM call.
4. LLM task `answer` (user text: the question is user input). Input: the question and numbered excerpts `[1]…[n]`. Output:

```json
{ "answerable": true, "sentences": [ { "text": "...", "citations": [1, 3] } ] }
```

5. Validate (code): every sentence has ≥ 1 citation; every citation number exists. Sentences failing validation are dropped. If nothing remains or `answerable = false` → "Các nguồn đã kiểm chứng chưa trả lời được câu hỏi này."
6. Recommendation filter on the final text. Questions asking what to buy or sell get a fixed reply: "FinMirror không đưa ra khuyến nghị mua hay bán. Đây là những gì các nguồn đã kiểm chứng nói về {ticker}." followed by the profile summary.

## API

`POST /tickers/{ticker}/ask` `{ "question": "..." }` → `{ "answer": [ { "text", "sources": [ { "n", "url", "domain", "tier", "published" } ] } ] }`

## Data

Logged as an `llm_calls` row; questions and answers are stored in `qa_log` (`user_id`, `ticker`, `question`, `answer`, `created_at`) and shown in the Journey.

## Acceptance tests

- [ ] Every answer sentence has a source link to evidence stored for that ticker.
- [ ] A question with no stored evidence makes no LLM call.
- [ ] "Should I buy X?" returns the fixed no-recommendation reply.
