# F3 – Text check: “Kiểm tra thông tin”

**SPEC:** §3.3, §4.4, §5 (`/api/reviews*`), §7 · **Depends on:** F1, F4 (pipeline), F5 (signals), F6 (idempotency, quota, filter)

## Purpose

Let a user paste a message about an investment, see which statements were checked against supported primary sources, what was found (with exact excerpts), what remains unknown, which parts are opinion or forecast, and which persuasion techniques the text uses.

## Input screen

| Element | Rule |
| --- | --- |
| Scope note | `check.scope` (SPEC §7 “Scope”) above the input, always visible |
| Text box | Placeholder `check.placeholder`; live character counter `n/3.000` |
| Length | 20–3,000 characters after trimming, counted in Unicode code points after NFC normalisation. Over 3,000: submit disabled and `check.too_long`; never truncated |
| URL only | If the trimmed text is one or more URLs and nothing else: `check.url_only`: “Hãy dán nội dung tin cần kiểm tra; bản này chưa đọc link trực tiếp.” URLs inside longer text are kept as text and never fetched |
| Submit | `check.submit`: “Kiểm tra”. Opens the consent sheet first if needed (F1). Disabled while a request is in flight |

## Waiting state

- One `POST /api/reviews` request; the screen shows an indeterminate indicator and `check.waiting`.
- The steps may be listed as a description (`check.steps`: “Phân tích nội dung → Tìm nguồn công khai → Đọc bằng chứng → Tổng hợp kết quả”) but are never ticked off; there is no per-step progress from the server.
- Client timeout = backend deadline + 10 s *(config)*. On client timeout the browser re-sends the **same** request with the **same** idempotency key once: if the server finished, it returns the stored result without new provider work; if still pending, it returns `409 pending` and the screen shows `check.still_running` with a manual “Thử tải lại kết quả” button that repeats the same-key request.

## Text normalisation and digest

`normalize(text)`: Unicode NFC → CRLF/CR to LF → trim → collapse every run of whitespace to one space. `digest = sha256(normalize(text))` (hex). The server stores the digest, never the text (SPEC §5).

## Same text in the same session

Validation and consent are checked first. Then, if the session already has an unexpired snapshot with the same digest, `POST /api/reviews` returns the most recent such snapshot (including one created by a recheck) with `source_mode = cache`, its original `checked_at`, and `reused: true`. No provider work, no quota use. Only an explicit recheck runs again.

## API

`POST /api/reviews` (requires `Idempotency-Key`)

```json
{ "text": "...", "ai_consent": true }
```

| Outcome | Status | Body |
| --- | --- | --- |
| Report produced (done or incomplete) | `201` (`200` when `reused`) | `{ "report_id": "...", "reused": false, "report": { ... } }` |
| Too short / too long / URL only | `422` | `too_short` · `too_long` · `url_only` |
| No consent | `422` | `consent_required` |
| Not Vietnamese (from extraction, F4) | `422` | `out_of_scope_language`, shown as `check.out_of_scope_language`: “Bản này chỉ hỗ trợ nội dung tiếng Việt.” No report; no review is charged |
| Session or IP quota reached | `429` | `session_quota` · `ip_quota` |
| Kill switch, concurrency limit or daily cap before extraction; extraction failed | `503` | `busy` with `reason`: `kill_switch` · `capacity` · `budget` · `ai_unavailable` |
| Kill switch or cap reached after extraction | `201` | Report with `status = incomplete` and limitation `budget_reached` (F4) |

Shared errors (`400`, `401`, `403`) are listed in the features README.

**Charging:** a review counts against the session and IP quotas only when a report is stored (a `201` from `/api/reviews` or `/recheck`). `422`, `429`, `503` and cache reuse are not counted. Credit spent on provider calls is accounted separately by the usage reservation (F6).
| Idempotency conflict / pending | `409` | `idempotency_conflict` · `pending` |

A `503 busy` has no report and is shown as `check.busy`: “Hệ thống đang bận hoặc tạm dừng AI. Bạn chưa bị tính lượt; hãy thử lại sau.” It must look different from a finished report whose claims are “Chưa đủ bằng chứng”.

`GET /api/reviews/{id}` → the snapshot if it belongs to the caller's session and has not expired; otherwise `404` (never `403`, so IDs of other sessions are not confirmed).

`POST /api/reviews/{id}/recheck` (requires `Idempotency-Key`)

```json
{ "text": "...", "ai_consent": true }
```

- `digest(text)` must equal the prior snapshot's digest, else `409 text_mismatch` with `check.text_changed`: “Nội dung đã thay đổi. Hãy dùng Kiểm tra để tạo lượt mới.”
- Runs the full pipeline fresh (no same-session reuse), with the same quotas, and stores a new snapshot with `prior_id` set. The prior snapshot is unchanged.
- If the browser no longer has the text (after reload), the recheck button opens the text box with `check.paste_again`: “Hãy dán lại nội dung gốc để kiểm tra lại.”

## Report

Field contract (SPEC §5):

```json
{
  "id": "rv_...", "prior_id": null,
  "checked_at": "<UTC ISO 8601>", "status": "done", "coverage": "complete",
  "source_mode": "live",
  "summary": { "key": "summary.checked", "counts": { "checked": 2, "confirmed": 1, "refuted": 0, "conflicting": 0, "not_enough": 1, "unchecked": 1, "opinion_forecast": 2, "signals": 3 } },
  "checked_sources": [ { "url": "...", "title": "...", "authority": "exchange", "read": true } ],
  "limitations": [ { "code": "cap_reached", "detail_key": "limit.cap_reached" } ],
  "claims": [ { "id": "c1", "text": "...", "original_span": "...", "type": "fact", "checked": true,
                "verdict": "not_enough_evidence", "explanation": "...", "evidence": [ ... ] } ],
  "persuasion_signals": [ { "type": "exclusivity", "span": "...", "explanation": "..." } ]
}
```

`summary` is never prose from the LLM. There are two keys: `summary.no_facts` when no Fact was extracted, otherwise `summary.checked`. The UI renders the key with the counts from fixed copy, using `{name}` placeholders, for example `summary.checked`: “Đã kiểm tra {checked} dữ kiện: {confirmed} được xác nhận, {refuted} bị bác bỏ, {conflicting} có nguồn mâu thuẫn, {not_enough} chưa đủ bằng chứng.” Zero-count parts are omitted by the template code. It never states a conclusion about the whole message.

Evidence item:

```json
{ "url": "https://...", "title": "...", "authority": "exchange",
  "date": "<ISO date or null>", "date_kind": "published | event | unknown",
  "retrieved_at": "<UTC ISO 8601>", "stance": "supports | refutes",
  "sentence_ids": [12, 13], "excerpt": "...",
  "role": "decisive | context", "note_key": null }
```

`role = context` items are shown under the claim with their `note_key` (for example `evidence.press_context`, `evidence.superseded`, `evidence.out_of_scope_entity`, `evidence.date_unknown`) and never affect the verdict.

Claim fields: `explanation` is `null` for unchecked claims and for opinions/forecasts (the UI shows fixed copy). The claim `text` written by the LLM passes the recommendation filter; on a hit the UI shows `original_span` instead.

`source_mode` is `live` or `cache` in this release. `sample` and `curated` are reserved for the rescue option in SPEC §9 and are not built unless the owner accepts that option; if built, the input and result must show the document count, capture date and scope (SPEC §5).

### Layout (top to bottom)

1. **Header:** `checked_at` (GMT+7), source label (`source.live` “Kiểm tra lúc …”, `source.cache` “Kết quả đã lưu lúc …”, `source.sample`, `source.curated`), status.
2. **Coverage:** the scope note `check.scope` again, `coverage.complete` / `coverage.partial` / `coverage.unavailable`, and each limitation as one line. When `status = incomplete`, the SPEC §7 “Incomplete” text is shown prominently.
3. **Summary** from fixed copy.
4. **Checked facts:** claim text, verdict badge (fixed label: “Đã xác nhận”, “Bị bác bỏ”, “Các nguồn mâu thuẫn”, “Chưa đủ bằng chứng”), explanation, and a collapsed evidence list. “Chưa đủ bằng chứng” always shows the SPEC §7 “Uncertainty” sentence; purported leaks use the F5 leak sentence.
5. **Not checked:** remaining Facts with “Chưa kiểm tra: đã đạt giới hạn”.
6. **Opinions and forecasts:** listed with `claim.no_verdict`: “Đây là ý kiến hoặc dự đoán, không có kết luận đúng/sai.”
7. **Persuasion signals** (F5): the input span highlighted and a fixed explanation.
8. **Actions:** inspect sources, `check.recheck` “Kiểm tra lại”, `check.try_practice` (optional link to F2), `check.done` “Xong”.
9. **Disclaimer.**

Evidence item: source title, authority label (`authority.regulator` “Cơ quan quản lý”, `authority.exchange` “Sở giao dịch”, `authority.issuer` “Doanh nghiệp”, `authority.press` “Báo chí (ngữ cảnh)”), publication/event date or `date.unknown` “Không rõ ngày”, `retrieved_at`, stance label, and the exact excerpt in quotation style. The URL opens in a new tab with `rel="noopener noreferrer"`. All text is inserted as text, never as HTML.

Colour rules: verdict badges use neutral shapes plus colour; a Confirmed badge never colours the whole card or the page. No green “safe” state exists.

### No checkable Fact

If extraction finds no Fact, the report has `coverage = complete`, the summary key `summary.no_facts` (“Không có dữ kiện nào cần kiểm tra trong nội dung này.”), and still lists opinions, forecasts and signals.

## Edge cases

| Case | Behaviour |
| --- | --- |
| Double tap on submit | Button disabled after the first tap; a second request with the same key would return `409 pending` |
| Network drop after submit | Same-key retry as in “Waiting state”; never a new key automatically |
| Report ID from another session | `404` |
| Report expired | `404`; the UI shows `check.expired` and offers a new check |
| Recheck while a recheck is pending | `409 pending` |

## Acceptance tests

- [ ] 19 characters → `422 too_short`; 3,001 → `too_long`; text is never truncated.
- [ ] A bare URL → `url_only`; a URL inside longer text is not fetched (mock fetcher asserts no call).
- [ ] Same text twice in a session → second response `reused: true`, `source_mode = cache`, no provider calls.
- [ ] Recheck with changed text → `409 text_mismatch`; with the same text → new ID, `prior_id` set, old snapshot unchanged.
- [ ] Another session's report ID → `404`.
- [ ] Mocked extraction failure → `503 busy` with no report and no review charged; mocked search failure after extraction → report with `status = incomplete`.
- [ ] Daily cap reached after extraction → report with limitation `budget_reached`.
- [ ] Mocked `extract` returning `language = en` → `422 out_of_scope_language`, no review charged.
- [ ] The result screen shows the scope note.
- [ ] Same idempotency key after the request finished returns the stored report without provider calls.
- [ ] No Fact in the input → `summary.no_facts`, opinions and signals still shown.
- [ ] Rendering a source title containing `<script>` shows it as text.
- [ ] The summary contains no LLM-generated text (asserted from the report structure).
