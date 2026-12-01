> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M6 – Level check

**Priority:** Must · **Depends on:** used by the `explain` task in M1, M2, M4

## Purpose

Set how reports are explained. A short quiz picks the starting level; a level switcher on every report changes it at any time.

## Levels

| Level | Shown as | Who | Explanation style (prompt instruction) |
| --- | --- | --- | --- |
| `beginner` | Mới bắt đầu | Has never invested | Short sentences, no jargon; any finance term explained in brackets; at most 3 sentences per claim |
| `basic` | Cơ bản | Knows stocks and basic terms | Common terms without explanation; up to 4 sentences per claim |
| `intermediate` | Trung cấp | Reads financial news regularly | Concise; mentions source types and dates explicitly |

Default `beginner`.

## Quiz

`content/level_check.yaml`: 5 multiple-choice scenarios, each with one best answer. Example topics:

1. A friend says a stock "chắc chắn tăng gấp đôi". What kind of statement is this? (Forecast)
2. Where do you find a company's official announcements?
3. What does EPS describe?
4. A stock you hold falls 20% in a week with no news. What do you check first?
5. What share of your money would you put in one stock as a beginner?

Scoring: 0–1 correct → `beginner`, 2–3 → `basic`, 4–5 → `intermediate`.

Offered once after first login and consent; skippable (stays `beginner`). There is no retake flow; the switcher replaces it.

## Level switcher

- Shown next to the summary line on every report (M1, M2, M4 result).
- Changing it saves the user's level (`PUT /me/level`) and reloads the report with `?level=`.
- Verdicts, evidence, holds and biases **never** depend on level. Only `explain` text changes.
- The report stores explanations per level. Opening a report at a level with no explanation yet runs only `explain` and stores it. The data sensitivity follows the report's run (M1/M4 user text, M2 public).

## API

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/level-check` | Questions without answers |
| POST | `/level-check` | `{ "answers": [...] }` → level and score |
| PUT | `/me/level` | `{ "level": "basic" }` |

## Data

`level_profile` (`user_id`, `level`, `score`, `answers`, `updated_at`).

## Acceptance tests

- [ ] Switching the level on a report changes its explanation text, while verdicts and evidence stay identical.
- [ ] Skipping the quiz leaves the user at `beginner`.
- [ ] Scoring boundaries map correctly (unit test).
