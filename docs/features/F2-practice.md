# F2 – Practice: “Thử trước khi đầu tư”

**SPEC:** §3.2, §5 (`/api/scenarios`, `/api/practice`), §7 · **Depends on:** F1 (session, consent), F6 (quota, filter) · **Used by:** F9 (path, lessons), F10 (real events reuse the budget, choice, maths and reflection)

## Purpose

Let a beginner make a decision with virtual money in an authored fictional situation, see favourable and adverse hypothetical consequences at once, and optionally get one reflection on the reason behind the choice. Each scenario is one lesson of the learning path; the lesson and quiz that follow are in F9.

## Scenario content

The path has about ten authored lessons (F9): scenarios, which live in content files, one per scenario, and fictional events (F10). Every company, group, person and ticker in them is invented and labelled. Scenarios written by the AI for a topic still being learned follow the same shape and practice rules (F11).

```yaml
id: scenario_a
order: 1              # position in the learning path
stage: 1              # 1 reading information | 2 prices and orders | 3 a complete round (F9)
topic: topic_exclusive_tip   # main topic (F9)
title: "..."
label: "Tình huống hư cấu"
setup:                 # what the user reads first: messages, posts, context
  - kind: message      # message | post | note
    author: "..."      # invented display name
    text: "..."
evidence:              # authored, never presented as retrieved news
  - label: "Tài liệu hư cấu"
    kind: primary        # optional: primary | press, shown as a source card like a real event's
    published_at: "YYYY-MM-DD"   # optional, invented
    title: "..."
    text: "..."
returns:
  favourable: 0.10     # +10 %
  adverse: -0.20       # -20 %
reasons:               # preset reasons for “Điều gì khiến bạn chọn vậy?”
  - id: r1
    text: "..."
curated:               # authored reflections, one per choice and one per preset reason
  wait:     { reflection: "...", question: "...?" }
  decline:  { reflection: "...", question: "...?" }
  allocate: { reflection: "...", question: "...?" }
  by_reason:
    r1: { reflection: "...", question: "...?" }
```

| Scenario | Situation (SPEC §3.2) | What it should make visible |
| --- | --- | --- |
| A | A fictional group claims an undisclosed corporate event, privileged access and a certain return | Exclusive access is not evidence; a certain return is a promise, not a fact |
| B | A different fictional company has an attributed event (an authored notice) but an unsupported price forecast | A real event does not establish a price outcome; new context, not a repeat of A |
| C | A notice from an invented issuer beside an article that retells it with extra claims | Where information comes from: primary source against press, and the publication date, read on source cards |
| Later lessons | One new topic each (F9 topics), in a different fictional context | Listed in the content files; the topic list and order are content, not code |

Content checks (unit test): every scenario loads; `order` values of scenarios and fictional events together are unique and consecutive from 1; `stage` is 1–3 and never decreases along the order; `topic` exists (F9); returns are whole basis points (e.g. `0.10`, `-0.20`) with `favourable > 0 > adverse`; every choice has a curated reflection; every preset reason of an authored scenario or event has a `by_reason` reflection, written so that it fits any choice; every `by_reason` key is an existing reason id; every question ends with “?”; the `curated` and `reasons` text contains no forbidden phrase from the recommendation filter (F6). `setup` and `evidence` are exempt, because scenario A must show scam wording.

## Budget and allocation

| Item | Rule |
| --- | --- |
| Budget presets | 500,000 · 2,000,000 (default) · 5,000,000 VND *(config)* |
| Custom budget | Whole VND, 100,000 to 100,000,000 *(config)* |
| Choice | `wait` (“Chờ thêm thông tin”), `decline` (“Không tham gia”), `allocate` |
| Allocation presets | 25 % (rounded down to whole VND) and 100 % of the budget |
| Custom allocation | Whole VND, 1 to budget |
| Wait / decline | Allocation is 0; the screen says `practice.no_exposure`: “Bạn chưa đặt khoản tiền ảo nào vào tình huống này.” |
| Real events | Use their own budget presets and an order (shares, order type, price) instead of an allocation; see F10 “Order simulation” |

## Maths

```
allocated_favourable = allocation × (1 + favourable)
allocated_adverse    = allocation × (1 + adverse)
total_favourable     = budget + allocation × favourable
total_adverse        = budget + allocation × adverse
```

- Inputs are integers. Compute in exact decimal arithmetic (Python `Decimal`; in the browser, integer maths on VND with the return expressed in basis points).
- Round half up to whole VND only when producing displayed or returned amounts. Each displayed value is rounded from its own exact value, not derived from another rounded value.
- Display format: thousands separated by “.”, suffix “ đ”, e.g. `2.050.000 đ`.

| Budget | Allocation | Fav. allocated | Fav. total | Adv. allocated | Adv. total |
| --- | --- | --- | --- | --- | --- |
| 2,000,000 | 500,000 (25 %) | 550,000 | 2,050,000 | 400,000 | 1,900,000 |
| 2,000,000 | 2,000,000 (100 %) | 2,200,000 | 2,200,000 | 1,600,000 | 1,600,000 |
| 2,000,000 | 333,333 | 366,666 | 2,033,333 | 266,666 | 1,933,333 |
| 2,000,000 | 0 (wait) | 0 | 2,000,000 | 0 | 2,000,000 |
| 2,000,000 | 5 | 6 (5.5) | 2,000,001 (2,000,000.5) | 4 | 1,999,999 |
| 100,001 | 25,000 (25 % preset, rounded down) | 27,500 | 102,501 | 20,000 | 95,001 |

`allocation_pct` = allocation ÷ budget × 100, rounded half up to one decimal place.

The browser computes outcomes instantly from the scenario's `returns`. `POST /api/practice` recomputes them; the server values are shown when they arrive and must equal the browser values (a mismatch is a bug, covered by a shared test table).

Both outcomes always appear together, with `practice.simulation_note` (SPEC §7 “Simulation”) and no probability, arrow or colour that suggests which is likely.

## Flow

1. **Path:** the scenario is opened from the learning path (F9), with its fictional label. No ticker, no pasted text.
2. **Read:** setup messages and authored evidence, each labelled fictional.
3. **Budget:** presets plus custom input.
4. **Choice:** wait, decline or allocate (presets or custom).
5. **Consequences:** appear as soon as the user confirms a valid choice, before any reason question. Changing budget, choice or reason clears any previous reflection; a changed choice must be confirmed again.
6. **Reason (optional):** “Điều gì khiến bạn chọn vậy?” with the preset reasons as buttons and a custom text box (1,000 characters max, counter shown). Choosing a preset is enough. No confidence slider.
7. **Reflection:** the user taps `practice.get_reflection`. If the request would send text to the AI (a typed reason, or a generated scenario) and consent has not been given this page session, the consent sheet (F1) opens first; a preset reason of authored content needs no consent. The request goes to `POST /api/practice`.
8. **Next:** open the lesson and quiz (F9), change the choice, return to the path, or go home.

The screen state of a scenario in progress lives only in browser memory; reload starts it over. Completed scenarios, lessons and quiz answers are progress kept by the server (F8).

## API

`GET /api/scenarios` → the fictional scenarios in path order without the `curated` block (reflections are served only by `/api/practice`), plus budget presets and bounds, and `client`: the config the page needs (text length bounds, reason length, polling interval, and the deadline + 30 s after which the page offers a reload; F3), so the frontend holds no *(config)* number of its own.

`POST /api/practice` (requires `Idempotency-Key`, F6)

```json
{
  "scenario_id": "scenario_a",
  "choice": "allocate",
  "virtual_budget_vnd": 2000000,
  "allocation_vnd": 500000,
  "reason": { "preset_id": "r1", "text": null },
  "ai_consent": true
}
```

`reason` is `null`, a preset (`preset_id`) or custom text (`text`, 1–1,000 characters after trimming), never both.

```json
{
  "consequences": {
    "allocation_pct": 25.0,
    "favourable": { "return": 0.10, "allocated_vnd": 550000, "total_vnd": 2050000 },
    "adverse":    { "return": -0.20, "allocated_vnd": 400000, "total_vnd": 1900000 }
  },
  "reflection": { "text": "...", "question": "...?", "span": "..." },
  "reflection_mode": "ai",
  "fallback_reason": null
}
```

| Validation failure | Response |
| --- | --- |
| Unknown `scenario_id` | `422 unknown_scenario` |
| `choice` not `wait`/`decline`/`allocate` | `422 invalid_choice` |
| Budget not an integer or outside bounds | `422 invalid_budget` |
| Allocation not an integer; `allocate` with allocation < 1 or > budget | `422 invalid_allocation` |
| `wait`/`decline` with allocation ≠ 0 | `422 invalid_allocation` |
| Both or neither of `preset_id`/`text` in a non-null reason; unknown `preset_id`; text too long | `422 invalid_reason` |

For a real event (F10) `scenario_id` is the event id and `consequences` holds one `historical` block instead of `favourable` and `adverse`.

Shared errors (`400`, `401`, `403`) are listed in the features README.

## Reflection

| Situation | `reflection_mode` | `fallback_reason` | Label shown |
| --- | --- | --- | --- |
| No reason given | `none` | `null` | none; no reflection block |
| Valid AI output | `ai` | `null` | none |
| Preset reason with an authored `by_reason` reflection, with or without consent: no LLM call | `curated` | `preset_reason` | `practice.curated` |
| `ai_consent = false` | `curated` | `no_consent` | `practice.curated`: “Phản hồi từ tình huống có sẵn.” |
| Kill switch, provider error, timeout or quota reached | `curated` | `ai_unavailable` | `practice.curated_ai_down`: “Phản hồi từ tình huống có sẵn; AI tạm thời không khả dụng.” |
| AI output fails validation or filter | `curated` | `invalid_output` | `practice.curated` |

Curated choice: for a preset reason with a `by_reason` entry, the fixed lead sentence of the choice *(config `choice_leads`)* followed by that reflection, with its question; otherwise the entry for the choice. Authored scenarios and events have an entry for every preset reason, so the AI reflects only on typed reasons there; generated scenarios (F11) have none, so their preset reasons go to the AI.

**LLM task `reflect`** (eligible provider only; timeout 15 s *(config)*; one retry on schema failure). Input: scenario title and setup summary, the choice, allocation percentage, the reason text (typed text, or the preset text of a generated scenario). Output schema:

```json
{ "span": "exact words from the reason", "reflection": "...", "question": "...?" }
```

Code checks, in order; any failure gives `invalid_output`:

1. `span` is found in the reason by the shared span matching rule (features README); the reason's own substring is returned as `span`.
2. `reflection` ≤ 300 characters, `question` ≤ 200 characters and ends with “?”.
3. Neither field contains buy/sell recommendation, price target, approval or safety wording (recommendation filter, F6).
4. Neither field contains a diagnostic label about the person (list in the filter config: e.g. “FOMO”, “tham lam”, “cả tin”, “bạn là người”).

The prompt tells the model: the situation is fictional; do not search, invent motives, judge the person or advise; reflect on the stated reason and ask one question about what is still unknown or what would happen if the assumption is wrong.

Each AI reflection counts against the per-session quota (20 per 24 hours *(config)*, F6). When the quota is reached the response is curated with `ai_unavailable`.

## Edge cases

| Case | Behaviour |
| --- | --- |
| User changes choice after a reflection | Old reflection is cleared; a new reflection needs a new tap and a new idempotency key |
| Custom reason only whitespace | Treated as no reason |
| Same key, same payload sent twice | Second response is the stored first response; no second LLM call |
| Reason contains a phone number or account number | Sent as written (user consented); never logged (F6) |

## Acceptance tests

- [ ] Maths table above passes in both the backend and the browser implementation.
- [ ] Consequences render before the reason question, with presets only (no typing).
- [ ] Every row of the validation table returns its error.
- [ ] Wait and decline show zero exposure and totals equal to the budget.
- [ ] Mocked LLM returning a span not in the reason → curated with `invalid_output`; a span that differs only in tone-mark placement or case is accepted and the reason's own words are returned.
- [ ] Mocked LLM returning “nên mua” or “bạn đang FOMO” → curated with `invalid_output`.
- [ ] Mocked provider timeout and kill switch → curated with `ai_unavailable` and its label.
- [ ] A preset reason of authored content → no LLM call, with or without consent; the text starts with the lead of the choice, then that reason's reflection, with `preset_reason`.
- [ ] Every preset reason of every authored scenario and event has a `by_reason` reflection.
- [ ] `ai_consent = false` → no LLM call; curated with `no_consent`.
- [ ] Every scenario screen offers the lesson (F9) after the consequences.
- [ ] Scenario content check (see “Scenario content”) passes.
