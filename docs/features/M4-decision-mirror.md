> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M4 – Simulated trading and Decision Mirror

**Priority:** Must · **Depends on:** M1 pipeline, M2 facts, PriceProvider ([ARCHITECTURE §7.4](../ARCHITECTURE.md#74-priceprovider)), M5 (lessons)

## Purpose

Users trade with virtual money. Before an order executes, Decision Mirror checks the reasons behind it, tags biases, and holds the order when key facts lack evidence or the position is too large. The user always makes the final decision.

## Simulator rules

| Rule | Default (config) |
| --- | --- |
| Starting virtual capital | 100,000,000 VND per user |
| Tradable tickers | `config/universe.yaml` (about 20 liquid tickers, each with a base price for the simulated fallback) |
| Order type | Market order at the current reference price |
| Lot size | 100 shares |
| Fees, taxes, T+ settlement | Ignored (shown as a note) |
| Short selling | Not allowed; sell ≤ held quantity |
| Price label | "Giá tham khảo đóng cửa ngày {date} ({source}), chỉ dùng cho mô phỏng" or "Giá mô phỏng" |

Portfolio value = cash + Σ(position qty × current reference price).

## Order flow

```mermaid
flowchart TD
    F["Order form<br/>ticker, side, qty,<br/>picked facts, reasons"] --> V["Validate (cash, lot, holdings)"]
    V --> C["Status: checking"]
    C --> M["Mirror: verify free-text reasons,<br/>tag biases, apply hold rules"]
    M --> H{"H1, H2 or H3?"}
    H -- no --> X["Re-validate → execute<br/>'Reasoning checked'"]
    H -- yes --> HD["Held: reasons, challenge questions, lesson"]
    HD --> R["Revise"] --> F
    HD --> P["Place anyway → re-validate → execute"]
    HD --> CA["Cancel"]
    M -- "pipeline error / no LLM" --> FL["Status: failed → retry"]
```

## Input

| Field | Rule |
| --- | --- |
| `ticker` | In the universe |
| `side` | `buy` or `sell` |
| `qty` | Positive multiple of 100; buy cost ≤ cash; sell ≤ held |
| `picked_claim_ids` | 0–5 Fact claims from the user's own reports (M1, M2) about this ticker |
| `reasons` | 0–1,000 characters of free text |
| `revised_from` | Set by the UI when the order revises a held order |

At least one picked fact or 20 characters of reasons is required. At most one order per user can be in `checking` at a time (otherwise `409`).

## Mirror logic

Runs as a verification with `input_type = order` (user text) and streams progress through the same SSE endpoint.

1. **Picked facts** keep their claim text and verdict from the earlier report. They are not searched again.
2. **Free-text reasons** go through the pipeline with ticker and company name as context: `decompose` → verify each new Fact (claim cache first) → verdicts. At most 5 new Facts.
3. **Key facts:** every picked fact and every Fact from the reasons.
4. **Hold rules** (code, `rules/hold.py`); all that match are reported:

| id | Applies to | Condition | Text shown |
| --- | --- | --- | --- |
| `H1_unverified_key_fact` | Buy and sell | A key Fact is Not enough evidence, Refuted or Conflicting | "Một lý do quan trọng chưa có nguồn vững chắc" |
| `H2_no_fact` | Buy | No key Fact is Confirmed (reasons are only opinions or forecasts) | "Lý do của bạn là dự đoán hoặc ý kiến, chưa phải dữ kiện đã kiểm chứng" |
| `H3_concentration` | Buy | Position value after the order > `max_position_pct` (30%) of portfolio value | "Lệnh này đưa {x}% vốn vào một mã" |

5. **Biases** (`rules/bias.py`), shown on every order, held or not. Catalog order:

| # | Bias | How it is detected |
| --- | --- | --- |
| 1 | `over_concentration` | Code: H3 fired |
| 2 | `rumor_driven` | Code: H1 fired **and** the LLM flags a hearsay phrase ("nghe nói", "group bảo", "người quen mách") |
| 3 | `fomo` | LLM: urgency or fear of missing out ("kẻo lỡ", "tăng mạnh quá", "phải vào ngay") |
| 4 | `herd` | LLM: following others ("ai cũng mua", "cả nhóm đã vào") |
| 5 | `price_anchoring` | LLM: a past price used as the reason ("giá từng 100k nên sẽ về lại") |

LLM task `bias` (user text, only when free-text reasons exist) returns `{ "biases": [ { "bias": "fomo", "trigger_phrase": "exact words" } ] }`. Code drops tags not in the catalog or whose phrase is not a substring of the reasons.

6. **Gaps and repeats** (code): every hold reason and every bias found is a *gap*, mapped to its lesson (M5 catalog). A gap gets `repeat_after_lesson = true` when the user passed that lesson's quiz (score ≥ 2) before this order was placed. This runs on every order, held or not, because biases are shown on every order.
7. **Challenge questions:** static templates per hold reason and bias in `content/challenges.yaml`, for example H2 → "Dữ kiện đã công bố nào ủng hộ dự đoán này?".
8. **Lesson** (held orders only): the first bias found in catalog order, else the first hold reason's lesson (mapping in M5). If that gap is a repeat, the lesson card says "Ôn lại" instead of "Học ngay".
9. **Execute or hold:** if no hold rule matches, re-validate cash/holdings at the current price and execute. If re-validation fails, status `rejected` with the reason.

`evidence_share` = Confirmed key Facts ÷ all claims in the order (picked facts + Facts, Opinions and Forecasts from the reasons). Shown in M7.

### Result

```json
{
  "status": "held",
  "label": null,
  "claims": [ { "claim_id": "uuid", "text": "...", "label": "Fact", "is_key": true, "picked": true, "verdict": "Confirmed", "evidence": [ ... ] } ],
  "hold_reasons": ["H3_concentration"],
  "position_pct_after": 80,
  "biases": [ { "bias": "over_concentration", "trigger_phrase": null } ],
  "challenges": ["..."],
  "gaps": [ { "key": "H3_concentration", "lesson_id": "position-sizing", "repeat_after_lesson": true },
            { "key": "over_concentration", "lesson_id": "position-sizing", "repeat_after_lesson": true } ],
  "lesson_id": "position-sizing",
  "evidence_share": 0.5
}
```

For executed orders `label` is "Lý do đã được kiểm tra nguồn" (Reasoning checked).

## Statuses and decisions

| Status | Meaning |
| --- | --- |
| `checking` | Mirror running |
| `held` | Waiting for the user's decision |
| `executed` | Passed Mirror and executed |
| `executed_after_hold` | User chose "place anyway" |
| `revised` | Replaced by a new order (`revised_from` on the new one) |
| `cancelled` | User cancelled |
| `rejected` | Cash, holdings or price no longer valid at execution |
| `failed` | Mirror could not finish (pipeline error, no LLM pool); retry allowed; never executes without Mirror |

| Decision on a held order | Effect |
| --- | --- |
| `revise` | Status `revised`; UI opens a prefilled form with `revised_from` = this order |
| `place_anyway` | Re-validate at the current price → `executed_after_hold` (or `rejected`) |
| `cancel` | Status `cancelled` |

## Repeatability

There is no Mirror-level cache. The same reasons give the same claims and verdicts while the claim and LLM caches are fresh; hold rules are recomputed from those verdicts and the current portfolio, so they always reflect the real position size. An order's result is stored permanently in `order.mirror_result`.

## API

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/universe` | Tradable tickers with reference price and label |
| GET | `/portfolio` | Cash, positions with reference prices, portfolio value |
| GET | `/facts?ticker=` | The user's Fact claims for the ticker, newest first, with verdicts and report links |
| POST | `/orders` | Body as Input → `202 { "order_id", "verification_id" }` |
| GET | `/orders`, `/orders/{id}` | History; order with Mirror result |
| POST | `/orders/{id}/decision` | `{ "decision": "revise \| place_anyway \| cancel" }` |
| POST | `/orders/{id}/retry` | Re-runs Mirror for a `failed` order |

## Data

`order` (`picked_claim_ids`, `reasons`, `status`, `hold_reasons`, `lesson_id`, `mirror_result`, `revised_from`, `evidence_share`, `price`), `order_bias`, `account`, `position`, `prices`, plus the verification rows of the Mirror run.

## UI

- Trade page: ticker picker (universe only), side buttons "Mua (mô phỏng)" / "Bán (mô phỏng)", quantity with live value and % of portfolio, price label.
- "Dữ kiện bạn đã kiểm tra" checklist from `/facts`; empty → "Bạn chưa kiểm tra dữ kiện nào cho mã này" with a button to open the M2 profile.
- Reasons text area with the hint "Viết lý do của bạn, ưu tiên dữ kiện đã kiểm tra".
- Mirror progress, then the result: claims with verdicts and labels, hold reasons, biases with highlighted phrases, challenge questions, lesson card, three decision buttons.
- A repeated gap shows the line "Bạn đã học bài «{lesson}» nhưng lần này vẫn mắc lại" under its hold reason or bias, once per lesson (`over_concentration` shares the H3 line).
- On execute: the "Reasoning checked" label with the note "Nghĩa là lý do của bạn có nguồn, không phải khuyến nghị giao dịch."
- Disclaimer on the page.

## Edge cases

| Case | Behaviour |
| --- | --- |
| Only picked facts, no free text | No LLM call; Mirror is instant |
| Reasons contain no checkable claims | Buy → H2; sell → no hold from H1/H2 |
| Picked fact is Refuted (for example "selling because the rumor was refuted") | H1 fires; the challenge asks the user to restate the reason as the confirmed fact |
| Price unavailable for a ticker | Ticker hidden from the picker; order rejected if it disappears mid-check |
| Cash spent by another order during a hold | `place_anyway` → `rejected` with "Không đủ tiền mặt" |
| Server restarts while `checking` | Order marked `failed` on startup; retry allowed |

## Acceptance tests

- [ ] Same reasons, ticker, side and portfolio within the claim-cache TTL give the same Mirror result, and the second run makes no new LLM or search calls.
- [ ] Executed label is "Lý do đã được kiểm tra nguồn"; no forbidden word (SPEC §5.7) appears on the trade page (UI text test).
- [ ] Hold rules: unit tests for H1, H2, H3, buy vs sell, and combinations.
- [ ] Bias validator drops tags with phrases not in the reasons.
- [ ] Demo case: one picked Confirmed fact + "giá chắc chắn tăng gấp đôi tháng sau" + 80% of capital → held with H3 only, the forecast shown as unverified, `over_concentration` tagged, `position-sizing` lesson assigned.
- [ ] Place anyway executes as `executed_after_hold`; with insufficient cash it becomes `rejected`.
- [ ] A Mirror failure leaves the order `failed`, never executed; retry completes it.
- [ ] Repeat detection: after passing `position-sizing`, a new buy above 30% marks `H3_concentration` and `over_concentration` with `repeat_after_lesson = true` and shows the repeat line; an attempt that scored 1/3 does not count as passed.
