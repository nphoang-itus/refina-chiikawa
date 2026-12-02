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

## Run model

A check is a bounded server-side run that the page follows by polling (SPEC §3.3, §5):

1. `POST /api/reviews` validates, checks consent and quotas, and either reuses a same-text snapshot or starts a run; it answers at once.
2. The run continues on the server whether or not the page stays open (F4, F6). Its deadline is 90 s *(config)*.
3. The page polls `GET /api/reviews/{id}` every 2 s *(config)* and shows the stage the server reports. When the run ends, the same response carries the report or the failure.

The report ID is put in the URL (`#/report/<id>`), so a reload, a locked screen or a lost connection only pauses polling; it resumes when the page is visible again.

## Waiting state

- The screen shows the four stages as a list (`stage.analysing` “Phân tích nội dung”, `stage.searching` “Tìm nguồn công khai”, `stage.reading` “Đọc bằng chứng”, `stage.preparing` “Tổng hợp kết quả”). A stage is marked active or done **only** from the `stage` the server returns; nothing is animated on a timer.
- If polling sees no end after deadline + 30 s *(config)*, the page shows `check.still_running` with a “Tải lại kết quả” button; the server marks such runs `interrupted` (F6).
- Polling pauses while the page is hidden (`visibilitychange`) and resumes on return.

## Text normalisation and digest

`normalize(text)`: Unicode NFC → CRLF/CR to LF → trim → collapse every run of whitespace to one space. `digest = sha256(normalize(text))` (hex). The server stores the digest, never the text (SPEC §5).

## Same text in the same session

Validation and consent are checked first. Then, if the session already has an unexpired snapshot with the same digest, `POST /api/reviews` returns the most recent one (including one created by a recheck) with `reused: true`: a finished one is shown with `source_mode = cache` and its original `checked_at`; a running one is simply followed. No provider work, no quota use. Only an explicit recheck runs again.

## API

`POST /api/reviews` (requires `Idempotency-Key`)

```json
{ "text": "...", "ai_consent": true }
```

| Outcome | Status | Body |
| --- | --- | --- |
| Run started | `202` | `{ "report_id": "...", "reused": false, "state": "running", "stage": "analysing" }` |
| Same text reused | `200` | `{ "report_id": "...", "reused": true, "state": "done" or "running" }` |
| Too short / too long / URL only | `422` | `too_short` · `too_long` · `url_only` |
| No consent | `422` | `consent_required` |
| Session or IP quota reached | `429` | `session_quota` · `ip_quota` |
| A review of this session is already running | `409` | `review_running` |
| Kill switch, daily cap, or no run slot free within 10 s *(config)* | `503` | `busy` with `reason`: `kill_switch` · `budget` · `capacity` |
| Idempotency conflict / pending | `409` | `idempotency_conflict` · `pending` |

Shared errors (`400`, `401`, `403`) are listed in the features README. A repeated request with the same key and body returns the first response (F6).

`GET /api/reviews/{id}` (session-owned, unexpired; otherwise `404`, never `403`, so IDs of other sessions are not confirmed):

| `state` | Body |
| --- | --- |
| `running` | `{ "state": "running", "stage": "analysing | searching | reading | preparing" }` |
| `done` | `{ "state": "done", "report": { ... } }`; the report's own `status` is `done` or `incomplete` |
| `failed` | `{ "state": "failed", "error": { "code": "...", "reason": "...", "message_key": "..." } }`, no report |

Failure codes of a run (no report is stored and no review is charged):

| Code | When | Shown as |
| --- | --- | --- |
| `out_of_scope_language` | Extraction says the text is not Vietnamese (F4) | `check.out_of_scope_language`: “Bản này chỉ hỗ trợ nội dung tiếng Việt.” |
| `busy` (`ai_unavailable`) | Extraction failed: provider error, timeout or invalid output after one retry | `check.busy` |
| `busy` (`kill_switch`, `budget`) | Kill switch or cap reached before extraction finished | `check.busy` |
| `interrupted` | The server restarted or the run passed its deadline without ending (F6) | `check.interrupted`: “Lượt kiểm tra bị gián đoạn. Bạn chưa bị tính lượt; hãy thử lại.” |

`check.busy`: “Hệ thống đang bận hoặc tạm dừng AI. Bạn chưa bị tính lượt; hãy thử lại sau.” A busy or failed run must look different from a finished report whose claims are “Chưa đủ bằng chứng”. If the kill switch or a cap trips **after** extraction, the run still finishes as a report with `status = incomplete` and limitation `budget_reached` (F4).

**Charging:** a review counts against the session and IP quotas only when its report is stored (`state = done`). Quota checks at submission count finished reviews plus the running one, so starting runs cannot exceed the cap. Rejections, failed runs and same-text reuse are not counted. Credit spent on provider calls is accounted separately by the usage reservation (F6).

`POST /api/reviews/{id}/recheck` (requires `Idempotency-Key`)

```json
{ "text": "...", "ai_consent": true }
```

- `digest(text)` must equal the prior snapshot's digest, else `409 text_mismatch` with `check.text_changed`: “Nội dung đã thay đổi. Hãy dùng Kiểm tra để tạo lượt mới.”
- Starts a fresh run (no same-session reuse) with the same checks and responses as `POST /api/reviews` (`202` with a new `report_id`); the new snapshot has `prior_id` set. The prior snapshot is unchanged.
- If the browser no longer has the text (after reload), the recheck button opens the text box with `check.paste_again`: “Hãy dán lại nội dung gốc để kiểm tra lại.”

## Report

Field contract (SPEC §5):

```json
{
  "id": "rv_...", "prior_id": null,
  "checked_at": "<UTC ISO 8601>", "status": "done", "coverage": "complete",
  "source_mode": "live",
  "summary": { "key": "summary.checked", "counts": { "checked": 2, "confirmed": 1, "refuted": 0, "conflicting": 0, "not_enough": 1, "unchecked": 1, "opinion_forecast": 2, "signals": 3 } },
  "checked_sources": [ { "url": "...", "title": "...", "authority": "exchange", "read": true, "read_via": "fetch" } ],
  "limitations": [ { "code": "cap_reached", "detail_key": "limit.cap_reached" } ],
  "claims": [ { "id": "c1", "text": "...", "original_span": "...", "type": "fact", "checked": true,
                "verdict": "not_enough_evidence", "explanation": "...", "explanation_key": null,
                "leak_note_key": "leak.unresolved", "evidence": [ ... ] } ],
  "persuasion_signals": [ { "type": "exclusivity", "span": "...", "explanation_key": "signal.exclusivity" } ],
  "consequence_question": true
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

Fixed text is never written by the server: it is sent as a copy key the page renders from `vi.json`. Claim fields: `explanation` is the generated explanation that passed its checks, else `null`. `explanation_key` is set exactly when `explanation` is `null`: `explain.<verdict>` for a checked Fact whose generated explanation failed or was skipped (F4 step 8), `claim.unchecked` for a Fact not checked, `claim.no_verdict` for opinions and forecasts. `leak_note_key` is `leak.unresolved` or `leak.confirmed_note` for a purported leak (F5), else `null`. `consequence_question` is true when the F5 condition holds. Each signal's `explanation_key` is `signal.<type>`. The claim `text` written by the LLM passes the recommendation filter; on a hit the UI shows `original_span` instead.

`source_mode` is `live` or `cache` in this release. `sample` and `curated` are reserved for the rescue option in SPEC §9 and are not built unless the owner accepts that option; if built, the input and result must show the document count, capture date and scope (SPEC §5).

### Layout (top to bottom)

1. **Header:** `checked_at` (GMT+7), source label (`source.live` “Kiểm tra lúc …”, `source.cache` “Kết quả đã lưu lúc …”, `source.sample`, `source.curated`), status.
2. **Coverage:** the scope note `check.scope` again, `coverage.complete` / `coverage.partial` / `coverage.unavailable`, and each limitation as one line. When `status = incomplete`, the SPEC §7 “Incomplete” text is shown prominently.
3. **Summary** from fixed copy.
4. **Checked facts:** claim text, verdict badge (fixed label: “Đã xác nhận”, “Bị bác bỏ”, “Các nguồn mâu thuẫn”, “Chưa đủ bằng chứng”), explanation, and a collapsed evidence list. “Chưa đủ bằng chứng” always shows the SPEC §7 “Uncertainty” sentence; purported leaks use the F5 leak sentence.
5. **Not checked:** remaining Facts with `claim.unchecked`: “Chưa kiểm tra: đã đạt giới hạn”.
6. **Opinions and forecasts:** listed with `claim.no_verdict`: “Đây là ý kiến hoặc dự đoán, không có kết luận đúng/sai.”
7. **Persuasion signals** (F5): the input span highlighted and a fixed explanation.
8. **Actions:** inspect sources, `check.recheck` “Kiểm tra lại”, `check.try_practice` (optional link to F2), `check.done` “Xong”.
9. **Disclaimer.**

Evidence item: source title, authority label (`authority.regulator` “Cơ quan quản lý”, `authority.exchange` “Sở giao dịch”, `authority.depository` “Tổng công ty Lưu ký”, `authority.issuer` “Doanh nghiệp”, `authority.press` “Báo chí (ngữ cảnh)”), publication/event date or `date.unknown` “Không rõ ngày”, `retrieved_at`, stance label, and the exact excerpt in quotation style. The URL opens in a new tab with `rel="noopener noreferrer"`. All text is inserted as text, never as HTML.

Colour rules: verdict badges use neutral shapes plus colour; a Confirmed badge never colours the whole card or the page. No green “safe” state exists.

### No checkable Fact

If extraction finds no Fact, the report has `coverage = complete`, the summary key `summary.no_facts` (“Không có dữ kiện nào cần kiểm tra trong nội dung này.”), and still lists opinions, forecasts and signals.

## Edge cases

| Case | Behaviour |
| --- | --- |
| Double tap on submit | Button disabled after the first tap; a second request with the same key returns the first response |
| Second submit while a run is going | `409 review_running`; the page follows the running one |
| Network drop or locked screen while waiting | Polling resumes on return; the run is unaffected |
| Report ID from another session | `404` |
| Report expired | `404`; the UI shows `check.expired` and offers a new check |

## Acceptance tests

- [ ] 19 characters → `422 too_short`; 3,001 → `too_long`; text is never truncated.
- [ ] A bare URL → `url_only`; a URL inside longer text is not fetched (mock fetcher asserts no call).
- [ ] `POST` returns `202` within 1 s with mocked providers that take 20 s; polling shows `analysing` → … → `done`.
- [ ] Stages shown are only those returned by the server (no timer in the client code).
- [ ] Closing the client connection right after `202` does not stop the run; the report is readable later.
- [ ] Same text twice in a session → second response `reused: true`, no provider calls; a finished one shows `source_mode = cache`.
- [ ] Recheck with changed text → `409 text_mismatch`; with the same text → new ID, `prior_id` set, old snapshot unchanged.
- [ ] Another session's report ID → `404`.
- [ ] Mocked extraction failure → `state = failed`, `busy (ai_unavailable)`, no review charged; mocked search failure after extraction → report with `status = incomplete`.
- [ ] Daily cap reached after extraction → report with limitation `budget_reached`.
- [ ] Mocked `extract` returning `language = en` → `failed` with `out_of_scope_language`, no review charged.
- [ ] A second `POST` while a run is going → `409 review_running`; quota counts the running review.
- [ ] The result screen shows the scope note.
- [ ] No Fact in the input → `summary.no_facts`, opinions and signals still shown.
- [ ] Rendering a source title containing `<script>` shows it as text.
- [ ] The summary contains no LLM-generated text (asserted from the report structure).
