> Historical reference only. Superseded by ../SPEC-en.md for the submission MVP. Do not implement this file as an active requirement.

# M5 – Catch-up lessons

**Priority:** Must · **Depends on:** M4 (assigns lessons), M7 (records attempts)

## Purpose

Right after Mirror finds a gap, give a short lesson about exactly that gap and a 3-question quiz.

The loop is: Mirror finds the gap → the user learns what was missing → the quiz checks understanding right away → the **next order** is the real test. If the same gap appears after the lesson was passed, Mirror says so (M4 "Gaps and repeats") and the Journey shows it (M7 "Kiến thức cần bổ sung"). Learning is measured by behaviour, not only by quiz scores.

## Content

Static files in `content/lessons/<id>.yaml`, written by the team in plain Vietnamese. No LLM generates lessons at runtime.

```yaml
id: position-sizing
title: "Đừng bỏ hết trứng vào một giỏ"
covers: [over_concentration, H3_concentration]
read_minutes: 2
body: |            # Markdown, at most ~300 words
  ...
quiz:
  - question: "..."
    options: ["...", "...", "...", "..."]
    answer: 1       # index of the correct option
    explanation: "..."
  - ...             # exactly 3 questions
```

## Lesson catalog

| id | Covers | Topic |
| --- | --- | --- |
| `position-sizing` | `over_concentration`, `H3_concentration` | Position size and diversification |
| `verify-before-trade` | `rumor_driven`, `H1_unverified_key_fact` | Checking a claim against official sources before acting |
| `fact-vs-forecast` | `H2_no_fact` | Telling facts, opinions and forecasts apart |
| `fomo` | `fomo` | Fear of missing out and urgency |
| `herd` | `herd` | Following the crowd |
| `price-anchoring` | `price_anchoring` | Anchoring on past prices |

Every bias and hold reason must map to exactly one lesson; a startup check fails if one does not.

## Assignment

Mirror assigns one lesson per held order (M4 step 8): the first bias found in catalog order, else the first hold reason's lesson. The other lessons that match the order are shown as links under "Bài học liên quan". All lessons are also listed on the **Bài học** page.

## "Vì sao bạn nhận bài này"

When the lesson is opened from an order (`order_id` given), a block above the body explains the link to the user's own decision. It is built by code from the order's Mirror result, with no LLM:

| Gap in the order | Line shown |
| --- | --- |
| Hold reason | Its hold text, for example "Lệnh này đưa 78% vốn vào một mã" |
| Bias with a trigger phrase | "Trong lý do bạn viết: «{trigger_phrase}»" |
| Any gap with `repeat_after_lesson` | "Bạn đã đạt bài này trước đây nhưng lần này vẫn mắc lại. Hãy đọc lại và làm lại quiz." |

Lines are de-duplicated: `over_concentration` has no phrase and always comes with `H3_concentration`, so only the H3 line is shown. Opened from the Lessons page, the block is not shown.

## Quiz

- 3 multiple-choice questions, one at a time, with the explanation after each answer.
- Score 0–3; **pass** at ≥ 2. Retries allowed; every attempt is stored.
- Passing is not required to revise or place an order; the held-order screen shows "Đã học xong ✓" once passed.

## API

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/lessons` | List with the user's best score |
| GET | `/lessons/{id}?order_id=` | Body and questions, without answer keys; with `order_id` (the user's own order) also the "Vì sao bạn nhận bài này" lines |
| POST | `/lessons/{id}/quiz` | `{ "answers": [1, 0, 2], "order_id": "optional" }` → score, per-question correctness and explanations |

## Data

`quiz_attempt` (`user_id`, `lesson_id`, `order_id` nullable, `score`, `answers`, `created_at`). Lesson content is loaded from files at startup.

## UI

- Lesson page: title, read time, "Vì sao bạn nhận bài này" block (from an order), body, then the quiz stepper.
- From a held order: the lesson card opens the lesson; "Quay lại lệnh của tôi" returns to the decision buttons.

## Acceptance tests

- [ ] Every bias and hold reason maps to a lesson with exactly 3 questions (startup check + unit test).
- [ ] A held order shows the mapped lesson; completing the quiz stores an attempt linked to the order.
- [ ] Answers are graded server-side; the lesson endpoint never returns answer keys.
- [ ] Opened from the demo order (80% of capital, "giá chắc chắn tăng gấp đôi tháng sau"), the lesson shows the hold text with the real percentage; opened from the Lessons page it shows no such block.
