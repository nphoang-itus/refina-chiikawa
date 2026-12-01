> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# S1 – Proactive alerts

**Priority:** Deferred (build only after every Must passes) · **Flag:** `alerts_enabled`, off by default · **Depends on:** M1 pipeline, M4 orders, worker

The team may replace this with a better idea later. Nothing in the Must features depends on it.

## Purpose

For open positions in the simulated portfolio, re-check the facts behind them on a schedule and alert the user when new information appears or when a key fact is no longer confirmed.

## Job

Worker job `recheck_positions`, every `alert_interval_hours` (default 12), only when `alerts_enabled`:

1. For each position with qty > 0, take the latest executed order for that ticker and its key Facts.
2. For each claim whose claim-cache entry is older than its TTL, re-verify it (pipeline steps 2–5). Claims shared by many users are verified once.
3. Compare with the result stored on the order and create alerts:

| Type | Condition |
| --- | --- |
| `challenged` | Verdict changed from Confirmed to Refuted, Conflicting or Not enough evidence |
| `new_information` | New tier 1–2 evidence for the claim, published after the order was placed |

4. At most one alert per (user, claim, type) per day.

Limits: `alert_max_claims_per_run` (default 20) and `alert_daily_cap` on LLM spend. Re-verification of order facts is user-text data.

## Alert content

```json
{ "id": "uuid", "ticker": "XXX", "type": "new_information", "claim": "...", "old_verdict": "Confirmed", "new_verdict": "Confirmed", "evidence": [ ... ], "verification_id": "uuid", "read": false }
```

Text: "Có thông tin mới về một lý do của vị thế {ticker}" or "Một lý do của vị thế {ticker} không còn được xác nhận". No suggestion to buy or sell.

## API

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/alerts` | Unread first |
| POST | `/alerts/{id}/read` | |
| POST | `/alerts/run-now` | Runs the job for the current user only (judge, demo, admin roles) |

## UI

Bell icon with unread count; alert list; each alert opens the claim with old and new evidence.

## Acceptance tests

- [ ] With the flag on, at least 1 real `new_information` alert can be triggered with `/alerts/run-now` on an actively covered ticker.
- [ ] With the flag off, no job runs and no alert UI is shown.
- [ ] No duplicate alerts within a day; the job stops at its caps.
