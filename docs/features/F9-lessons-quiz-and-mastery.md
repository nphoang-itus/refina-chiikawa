# F9 – Learning path, lessons, quiz and mastery

**SPEC:** §1, §3.2, §5, §7, §8 · **Depends on:** F2 (scenarios, practice), F8 (progress), F6 (quotas, filter) · **Used by:** F10, F11

## Purpose

Turn practice into a short learning path. After each scenario the user gets a lesson written for their own choice and reason, then a short quiz. Code grades the quiz, keeps a mastery level per topic, notices recent decision habits and picks what comes next, including how much of a real order the user handles (F10 “Order levels”) and new fictional practice for what is still being learned (F11). The AI personalises the explanation; it never decides what is correct.

## Topics

Topics live in content files, one per topic (`content/topics/<id>.yaml`). A topic is an idea a beginner can learn from one scenario, for example “tin độc quyền không phải bằng chứng”, “sự kiện thật chưa quyết định giá”, “lợi nhuận cam kết”, “nguồn gốc so với báo chí”, “tỷ trọng tiền ảo”. Real events (F10) also teach how an order works, with the topics `topic_lot_and_tick` (“lô và bước giá”), `topic_price_band` (“biên độ trần sàn”) and `topic_fees_tax_settlement` (“phí, thuế và ngày cổ phiếu về tài khoản”); their key points cite the event's `rules` source, and their mastery sets the order level (F10).

```yaml
id: topic_exclusive_tip
title: "..."
key_points:            # authored, short, checked by the filter
  - id: k1
    text: "..."
    sources: [s1]      # optional; order topics cite the rules they teach
  - id: k2
    text: "..."
lesson:                # authored fallback lesson, built from the key points
  - heading: "..."
    body: "..."
questions:             # authored bank, at least 4 per topic
  - id: q1
    text: "...?"
    options:
      - { id: a, text: "...", correct: false, explanation: "..." }
      - { id: b, text: "...", correct: true,  explanation: "..." }
      - { id: c, text: "...", correct: false, explanation: "..." }
check:                 # order topics only: one question for the concept card (F10), same shape, not in the bank
  id: q0
  text: "...?"
  options: [...]
sources:               # optional; same shape as event sources (F10), excerpts checked by check_sources.py
  - id: s1
    url: "https://..."
    publisher: "..."
    kind: primary      # primary | press
    published_at: "YYYY-MM-DD"   # or null with published_at_note
    excerpt: "..."
    retrieved_at: "YYYY-MM-DDTHH:MM:SSZ"
```

Content checks (unit test): every scenario's `topic` exists; source ids are unique and every key point cites only known sources; the `check` question id is not in the bank; every topic has 3–6 key points and at least 4 questions *(config)*; each question has 3–4 options and exactly one correct option; every question ends with “?”; key points, lessons, questions and explanations pass the recommendation filter (F6).

## Learning path

| Part | Content |
| --- | --- |
| Beginner lessons | About ten authored fictional lessons in a fixed order, each with one main topic and a stage: scenarios (F2) and fictional events (F10). Scenarios A and B are the first two |
| Real events | The reviewed library from F10, each event tagged with one or more topics, a level (`basic`, `advanced`) and optionally the habits it speaks to |
| More practice | A reviewed real event the user has not completed, chosen by code (rule 2 below), offered once the beginner lessons are done |

**Stages.** Each lesson adds one thing a real event uses.

| Stage | Lesson | Topic | Kind (order form) | New for the user |
| --- | --- | --- | --- | --- |
| 1 Reading information | A | `topic_exclusive_tip` | Scenario | An exclusive tip is not evidence |
| | B | `topic_event_vs_price` | Scenario | A real event does not set a price |
| | C | `topic_source_origin` | Scenario with source cards | Primary source, press, publication date |
| 2 Prices and orders | D | `topic_reading_prices` | Fictional event (`watch`) | Share, ticker, session, closing price, the price chart |
| | E | `topic_lot_and_tick` | Fictional event (`simple`) | Lot and price step; amount to shares |
| | F | `topic_price_band` | Fictional event (`simple`), with a ceiling-locked session | Reference, ceiling, floor |
| 3 A complete round | G | `topic_fees_tax_settlement` | Fictional event (`simple`) | Fees, tax, settlement, reading the bar chart of the result |
| | H | `topic_order_types` | Fictional event (`limit`) | Opening-price order against limit order |
| | I | `topic_virtual_share` | Fictional event (`simple`) | How much of the budget one order takes |
| | J | `topic_whole_event` | Fictional event (`full`), with an index | A whole event from sources to result |

`path.stage_<n>_title` names each stage and `path.stage_<n>_goal` says what the user will learn in it.

Nothing is locked. The path screen (`#/path`) lists the beginner lessons grouped by stage with their state (`path.state_new`, `path.state_done`), then the real events under `path.events_title` with the note `path.events_note` (“Dành cho bạn đã học xong các bài cơ bản”), then “more practice”: `path.practice_more` opens the event of rule 2 (`practice_next`) once every beginner lesson is done, above any generated scenarios saved earlier (F11). It also shows the current order level (`path.order_level_*`, F10) and the active habits (below). One item is marked as the suggestion.

**Suggestion (code, in order):**

1. The first beginner lesson not yet done.
2. Otherwise a real event not yet done, ordered by: the learner’s level (`basic` first while the order level is below `full`, `advanced` first at `full`), then tagged with an active habit, then most topics in `learning`, then library order. The level is a preference: every unfinished event is eventually offered.
3. Otherwise a review of the topic in `learning` with the oldest last answer.
4. Otherwise no suggestion and `path.all_done`.

**Library demand.** `python -m app.ops demand` prints counts only: learners with progress, how many of them have fewer than 2 unfinished events at their level, and their active habits. No session, account, answer or reason is output. The event tool uses it to decide what to look for (F10).

## Habits

A habit is a pattern in the user's own recent decisions, computed by code from completions (F8) when read; it is not stored and never comes from the LLM. Rules *(config)*, each over the user's last 5 completions:

| Habit | Active when |
| --- | --- |
| `buy_after_rise` | At least 2 buys on real events whose decision-session close was at least 3 % above the previous close |
| `buy_after_fall` | At least 2 buys on real events whose decision-session close was at least 3 % below the previous close |
| `large_share` | At least 2 of the last 3 allocations (fictional allocation, or event buy value) were at least 50 % of the virtual budget |

The path shows each active habit with fixed copy (`habit.<id>`) that describes the decisions only, for example “Trong 5 lần gần đây, bạn mua 2 lần ngay sau phiên giá tăng mạnh.”, and with `habit.note` (“Đây là mô tả các lựa chọn gần đây của bạn, không phải nhận xét về bạn.”). No habit is a label of the person, a score or a judgement that the choice was wrong.

Each habit has an authored note in `content/habits/<id>.yaml` (2–4 short points, checked by the recommendation filter) used by the lesson below and by the suggestion. Events list the habits they speak to in an optional `habits` field (F10).

## Lesson

After the consequences of a scenario (and the optional reflection), the user taps `lesson.open` (“Xem bài học”). The browser sends `POST /api/lessons`. If AI consent has not been given in this page session, the consent sheet (F1) opens first; declining gives the authored lesson.

**LLM task `lesson`** (eligible provider only; timeout 20 s *(config)*; one retry on schema failure). Input: the topic title and key points, the scenario title and summary, the choice and allocation percentage, the reason text if any, the user's mastery level for the topic and the authored notes of the user's active habits. For a real or fictional event (F10) the input also has the event's context and outcome sentences, never anything else about the company.

```json
{
  "sections": [
    { "heading": "...", "body": "...", "key_point_ids": ["k1", "k2"] }
  ],
  "personal": { "span": "exact words from the reason", "text": "..." },
  "habit": { "habit_id": "buy_after_rise", "text": "..." }
}
```

Code checks, in order; any failure gives the authored lesson with `fallback_reason: invalid_output`:

1. 2–4 sections *(config)*; heading ≤ 80 and body ≤ 600 characters *(config)*.
2. Every `key_point_ids` entry exists in the topic, every section cites at least one, and together the sections cite at least two different key points.
3. `personal` is optional; when present, `span` is found in the reason by the shared span rule (features README) and `text` ≤ 300 characters. Without a reason, `personal` must be absent. `habit` is optional; when present, `habit_id` is one of the user's active habits and `text` ≤ 300 characters *(config)*. Without an active habit, `habit` must be absent.
4. No field contains recommendation, price-target, approval or safety wording, or a person label (F6).
5. No field names a company, ticker or person that is not in the scenario input (checked against the scenario's entity list and the ticker pattern; the market terms HOSE, HNX, UPCoM, ATO, ATC, LO and VND are not names).
6. When the reason is custom text, no section, `personal` or `habit` text contains the reason or the cited span (shared span rule), so a saved lesson never stores the user's words without reason-storage consent (F8).

| Situation | `lesson_mode` | `fallback_reason` | Label shown |
| --- | --- | --- | --- |
| Valid AI output | `ai` | `null` | `lesson.ai_label` (SPEC §7) |
| `ai_consent = false` | `authored` | `no_consent` | `lesson.authored` |
| Kill switch, provider error, timeout or quota | `authored` | `ai_unavailable` | `lesson.authored_ai_down` |
| Output fails a check | `authored` | `invalid_output` | `lesson.authored` |

The lesson ends with the button `lesson.check_real` (“Tự kiểm tra một tin thật”), which opens the text check (F3) with an empty input.

Lessons are saved as progress (F8): `GET /api/lessons` lists them and `#/lessons/<id>` shows one again. A saved lesson is shown as it was generated; it is not regenerated.

## Quiz

Shown under the lesson. Three questions *(config)*, chosen by code from the authored banks:

1. Two from the lesson's topic, preferring questions the user has not answered.
2. One from the user's weakest other topic in `learning`; if none, a third from the lesson's topic.

The response to `POST /api/lessons` carries the questions without the correct flags or explanations. The user answers all or skips; `POST /api/quiz-answers` grades them on the server and returns, per question, whether it was correct, the correct option id and the authored explanations of the chosen and the correct option, plus the updated mastery.

No AI call grades or explains quiz answers. No total score is shown; each answer shows `quiz.correct` or `quiz.incorrect` with its explanation.

## Mastery

Per topic, from the user's answers to that topic's questions:

| Level | Rule *(config)* | Label |
| --- | --- | --- |
| `new` | No answer yet | `mastery.new`: “Chưa học” |
| `learning` | Fewer than 2 correct among the last 3 answers | `mastery.learning`: “Đang học” |
| `understood` | At least 2 correct among the last 3 answers | `mastery.understood`: “Đã nắm” |

The path screen shows the label per topic with `mastery.note` (SPEC §7). Mastery is never a number, percentage, grade or readiness to invest.

## API

| Method | Path | Request | Response |
| --- | --- | --- | --- |
| GET | `/api/path` | – | Beginner lessons (each with kind `scenario` or `event` and its stage), real events and saved generated scenarios with state, `practice_next` (event id or null), topic mastery, `order_level` (F10), active `habits`, suggestion (id and kind: `lesson`, `event` or `review`) |
| POST | `/api/lessons` | `scenario_id`, `choice`, `allocation_vnd`, `virtual_budget_vnd`, `reason` (as F2), `ai_consent`; `Idempotency-Key` | `lesson_id`, `sections`, `personal`, `lesson_mode`, `fallback_reason`, `questions` (id, text, options with id and text) |
| GET | `/api/lessons` | – | Saved lessons: id, scenario id and title, time |
| GET | `/api/lessons/{id}` | – | The saved lesson with its questions and any answers; `404` for another session or account |
| POST | `/api/quiz-answers` | `lesson_id`, `answers: [{question_id, option_id}]`; `Idempotency-Key` | Per answer: `correct`, `correct_option_id`, explanations; updated `mastery` |

`POST /api/lessons` also completes the scenario in progress (F8). The validation rules of `POST /api/practice` (F2) apply to the shared fields. A second answer to the same question of the same lesson returns `409 already_answered`. Each AI lesson counts against the lesson quota (F6); when reached, the lesson is authored with `ai_unavailable`.

## Edge cases

| Case | Behaviour |
| --- | --- |
| User opens the lesson twice for the same choice | A new key creates a new lesson; both are saved |
| Bank exhausted for a topic | Questions repeat, oldest answered first |
| Reason contains personal data | Sent to the AI with consent (F2); stored only under F8 storage consent; never logged |
| Guest signs in after a lesson | The lesson and answers move to the account (F8 merge) |

## Acceptance tests

- [ ] Topic content checks pass.
- [ ] The path lists the beginner lessons in order and by stage, scenarios and fictional events together; the first unfinished one is suggested whichever its kind.
- [ ] Mocked `lesson` output citing an unknown key point, citing one key point only, with a span not in the reason, with “nên mua”, or naming a ticker outside the scenario → authored lesson with `invalid_output`.
- [ ] `ai_consent = false` → no LLM call; authored lesson with `no_consent`.
- [ ] Kill switch and quota → authored lesson with `ai_unavailable`.
- [ ] Questions in the lesson response carry no correct flags or explanations.
- [ ] Grading follows the authored correct option; answering the same question twice returns `409 already_answered`.
- [ ] Mastery levels follow the table for answer sequences such as (✗), (✓ ✗), (✓ ✓), (✓ ✗ ✓), (✓ ✓ ✗ ✗).
- [ ] Suggestion order follows the rules for fixed progress fixtures, including the level preference, the habit tag and the review once every event is done; `practice_next` is the rule 2 event.
- [ ] Library demand counts fixed progress fixtures and outputs no identifier.
- [ ] A lesson that copies a custom reason into its text → authored lesson with `invalid_output`; market terms alone do not fail check 5.
- [ ] Habits follow the table for fixed completion fixtures; none is active with fewer completions than a rule needs.
- [ ] Mocked `lesson` output with a `habit` that is not active, or with a `habit` when none is active → authored lesson with `invalid_output`.
- [ ] A saved lesson reopened later shows the same text.
