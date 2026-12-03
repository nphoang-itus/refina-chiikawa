# F11 – Generated practice scenarios

**SPEC:** §1, §2, §3.2, §5, §7, §8 · **Depends on:** F2 (practice engine), F9 (topics, mastery, habits), F6 (quotas, filter) · **Used by:** F9 (suggestion)

**Status: runtime generation is retired.** `learning.scenario.enabled` is `false` *(config)*: `POST /api/generated-scenarios` answers `503 generation_unavailable` without a model call, and the path no longer offers or suggests it. “More practice” now opens reviewed real events (F9, F10). Scenarios saved earlier are still shown, practised, taught, exported, merged and deleted as below. The generation rules and their tests are kept for the switch.

## Purpose

After the authored beginner lessons, give the user more practice on what they are still learning. The AI writes a new **fictional** scenario for one topic of the authored scenarios that is in `learning` and, when the user has a recent decision habit (F9 “Habits”), sets the situation so that the habit matters. Code chooses the topic, the habit and every name in the scenario; code checks the output; the practice maths, quiz and mastery stay as F2 and F9. Nothing about a real company is written or searched.

## When it is offered (only if enabled)

- AI consent is needed (F1 consent sheet). Without it, or when generation fails, the response is `generation_unavailable`, never a half-checked scenario.
- No screen offers generation.

## Input chosen by code

| Field | Rule |
| --- | --- |
| Topic | Only topics of the authored scenarios (F2). Requested topic if it is one of them and in `learning`; otherwise the one of them in `learning` with the oldest last answer; otherwise the one of them with the oldest last answer |
| Habit | The first active habit of the user (F9), or none |
| Names | One invented company name, one invented group or channel name and two invented person display names, drawn at random from `content/fictional_names.yaml`; no ticker or stock code |
| Level | `basic` until every topic of the authored scenarios is `understood`, then `advanced` |
| Returns | The defaults of F2 (+10 % and −20 %) *(config)*, set by code, never by the model |

The input to the model is only: the topic title and key points, the habit's authored note (F9), the names, the level and the output limits. It never contains the user's reasons, any check text or anything about a real company.

## LLM task `scenario`

Eligible provider only; timeout 30 s *(config)*; one retry on schema failure and one new attempt when the code checks fail.

```json
{
  "title": "...",
  "setup": [ { "kind": "message", "author": "...", "text": "..." } ],
  "evidence": [ { "title": "...", "text": "..." } ],
  "reasons": [ { "id": "r1", "text": "..." } ],
  "curated": {
    "wait": { "reflection": "...", "question": "...?" },
    "decline": { "reflection": "...", "question": "...?" },
    "allocate": { "reflection": "...", "question": "...?" }
  },
  "key_point_ids": ["k1", "k2"]
}
```

Code checks, in order; a failure discards the output. The model is asked once more (one new attempt, without a second quota charge); if that output fails too, the user gets `generated.unavailable`. The code of the first failed check is logged, never the text (F6):

1. Shape and limits *(config)*: title ≤ 80 characters; 2–4 `setup` items, each `kind` in `message | post | note` and `text` ≤ 400; 0–2 `evidence` items, `text` ≤ 400; exactly 3 reasons `r1`–`r3`, each ≤ 120; each reflection ≤ 300 and each question ≤ 160 ending in “?”.
2. Every `author` is one of the given person, group or channel names.
3. `key_point_ids` names at least two key points of the topic.
4. No field contains a ticker-like code (the F9 ticker pattern; the market terms HOSE, HNX, UPCoM, ATO, ATC, LO and VND are not codes), a URL, an e-mail address or a phone number, or a company, issuer or person name from the issuer list (`sources.yaml`), the real-event library or the names pool other than the given ones.
5. `title`, `reasons` and `curated` pass the recommendation filter and contain no person label (F6). `setup` and `evidence` are exempt from the recommendation phrases, as authored scenarios are (F2), so that a scenario can show scam wording; they are still checked by rule 4.

A valid output gets an id `gen_<random>`, the label `generated.label`, the returns of the input and the topic. It is stored as progress (below) and opened at `#/practice/<id>`.

## Practice, reflection, lesson and quiz

The generated scenario is practised exactly as a fictional lesson (F2): budget, choice, consequences, optional reason and reflection, then the lesson and quiz (F9). The curated reflections from the output are the fallback for `reflect`; they are per choice only, so a preset reason of a generated scenario goes to the AI like a typed one (F2). The lesson's entity check (F9 check 5) uses the given names. The `evidence` items are shown with `generated.evidence_label` (“Tài liệu hư cấu”), never as retrieved news.

## Storage

A generated scenario belongs to its guest session or account like other progress (F8): it is listed under the path's practised items, counted in completions, included in export, moved on sign-in merge and deleted with the session or account. It is never shown to another session or account (`404`).

## API

| Method | Path | Request | Response |
| --- | --- | --- | --- |
| POST | `/api/generated-scenarios` | `topic_id` (optional), `ai_consent`; `Idempotency-Key` | `201` the scenario in the F2 scenario shape (without `curated`) plus `generated: true`; or `503 generation_unavailable` with `fallback_topic_id` |
| GET | `/api/generated-scenarios/{id}` | – | The stored scenario; `404` for another session or account |

`POST /api/practice` and `POST /api/lessons` accept a generated id as `scenario_id` with the F2 fields. `ai_consent = false` returns `422 consent_required` without a model call. Each generation counts against the scenario quota (F6); when reached the response is `503 generation_unavailable` with reason `quota`.

## Edge cases

| Case | Behaviour |
| --- | --- |
| No topic in `learning` and none answered | The first topic of the authored scenarios |
| Only event topics in `learning` | A topic of the authored scenarios by the same rule; the path suggests a review of the event topic, not a generated scenario |
| The user asks twice with the same key | The stored scenario is returned (idempotency, F6) |
| Kill switch on | `503 generation_unavailable`, no model call |
| Output names an allowed person inside a message text | Allowed; only names outside the given set fail rule 4 |

## Acceptance tests

- [ ] Mocked output with an unknown author, a three-letter upper-case code, a URL, a phone number, a real issuer name, one key point only, “nên mua” in a reflection, or a question without “?” → `503 generation_unavailable`, nothing stored.
- [ ] A first output that fails a code check and a second that passes → `201`, one quota charge; two failing outputs → `503`, the failed check code logged without text.
- [ ] Output that uses only the market terms HOSE, HNX, UPCoM, ATO, ATC, LO and VND passes rule 4; an order topic is never chosen.
- [ ] The model input contains no reason text, no check text and no real company, and the names come from the pool.
- [ ] Returns in the stored scenario are the configured defaults whatever the model returns.
- [ ] `ai_consent = false` → `422 consent_required`, no model call; kill switch and quota → `503 generation_unavailable`.
- [ ] A generated scenario is practised, gets a lesson and quiz, and updates mastery like an authored one.
- [ ] Another session gets `404`; export, sign-in merge and deletion include generated scenarios.
