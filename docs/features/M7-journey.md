> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M7 – Journey and progress

**Priority:** Must · **Depends on:** M1–M5 data

## Purpose

Show the user's history of checks and decisions, and whether their decisions become better grounded in evidence.

## Screen: Hành trình

### Metrics (top)

| Metric | Formula |
| --- | --- |
| Lần kiểm tra | Count of the user's M1 and M2 verifications |
| Lệnh đã điều chỉnh sau khi bị giữ | Held orders whose decision was `revise` or `cancel` |
| Tỉ lệ lý do có nguồn | Mean `evidence_share` of the first 3 decided orders vs the latest 3, shown "từ x% lên y%". Hidden until the user has at least 2 decided orders (then first 1 vs latest 1) |

Decided orders: status `executed`, `executed_after_hold`, `revised` or `cancelled`.

### Kiến thức cần bổ sung

A card under the metrics, one row per lesson that Mirror has linked to at least one of the user's orders (through the order's `gaps`, M4):

| Column | Value |
| --- | --- |
| Lesson | Title, links to the lesson |
| Lần mắc | Number of the user's orders with a gap mapped to this lesson |
| Trạng thái | **Chưa học**: no passing attempt. **Đã học**: passed, and no order since the latest pass has this gap. **Mắc lại sau khi học**: an order placed after the latest pass has this gap |

Sorted: Mắc lại sau khi học, then Chưa học, then Đã học. Hidden when no order has a gap. Passing the quiz again moves a "Mắc lại" row back to "Đã học" until the next repeat.

### Timeline

The latest 50 events, newest first, no filters or paging. Each links to its detail.

| Event | Shown |
| --- | --- |
| Rumor check | First 80 characters, fraud level, verdict counts |
| Ticker profile | Ticker, key-facts status |
| Order | Ticker, side, qty, status, evidence share, biases |
| Lesson | Title, best score |
| Alert (only if S1 is enabled) | Ticker, alert type |

Running and failed checks also appear, with their status.

### Compare decisions

- The user selects 2 orders. Default: the latest revised order and its revision.
- Side-by-side columns (stacked on mobile): reasons, claims with verdicts and labels, evidence share, hold reasons, biases, status, lesson.
- Differences are highlighted (for example evidence share 33% → 100%).

## Empty states

- No events → "Bạn chưa có hoạt động nào" with the sample chips.
- Fewer than 2 orders → compare explains "Đặt và sửa một lệnh để so sánh hai quyết định".

## API

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/journey` | Latest 50 events |
| GET | `/journey/metrics` | Metrics above, plus `knowledge_gaps: [{ lesson_id, times, status }]` |
| GET | `/journey/compare?a={order_id}&b={order_id}` | Both orders with Mirror results; both must belong to the user, else 403 |

## Data

Reads existing tables; no new tables. Metrics are computed on request.

## Acceptance tests

- [ ] Every verification, order and quiz attempt appears in the timeline.
- [ ] Two decisions can be compared on one screen; a revision is preselected against its original.
- [ ] Metrics match hand-computed values on the judge seed data.
- [ ] Knowledge gaps: a gap with no pass shows Chưa học; pass then no repeat shows Đã học; pass then a new order with the same gap shows Mắc lại sau khi học; passing again shows Đã học.
- [ ] A user cannot load another user's orders in compare (403).
