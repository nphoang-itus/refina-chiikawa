# F10 – Real-event library

**SPEC:** §1, §2, §3.2, §7, §8, §9 · **Depends on:** F2 (practice engine), F9 (topics, lessons) · **Uses:** F4 text utilities and safe fetcher (build time only)

## Purpose

After the beginner lessons, let the user practise on things that really happened to listed Vietnamese companies: an official announcement, a company benefiting from a policy, a strategy change, a dispute or scandal. The user decides with virtual money as of a past date, then sees what the price actually did afterwards, with every statement traceable to a cited source. The library is built and reviewed before release; nothing about a real company is generated at runtime.

## Event content

One file per event in `content/events/<id>.yaml`, built by the event tool (below) and reviewed by the owner.

```yaml
id: event_xxx
title: "..."                     # neutral, no judgement of the company
level: basic                     # basic | advanced
topics: [topic_event_vs_price]   # F9 topic ids
company: { name: "...", ticker: "XXX", exchange: HOSE }   # HOSE | HNX | UPCOM
decision_date: "YYYY-MM-DD"      # the user decides after the close of this session
context:                         # what was public on or before decision_date
  - text: "..."                  # one short sentence
    sources: [s1]
outcome:                         # what happened after decision_date
  - text: "..."
    sources: [s2]
sources:
  - id: s1
    url: "https://..."
    publisher: "..."
    kind: primary                # primary | press
    published_at: "YYYY-MM-DD"   # or null with published_at_note
    excerpt: "..."               # exact text from the page, ≤ 400 characters
    retrieved_at: "YYYY-MM-DDTHH:MM:SSZ"
prices:
  source: "..."                  # data provider name, shown under the chart
  adjusted: true                 # adjusted for dividends and splits
  corporate_actions: []          # actions inside the window, or empty
  closes:                        # sessions from window.before to window.after
    - { date: "YYYY-MM-DD", close_vnd: 25300 }
  window: { before: 10, after: 20 }   # sessions *(content)*
  checks:                        # official closes compared at build time
    - { date: "YYYY-MM-DD", official_close_vnd: 25300, url: "https://..." }
return_bp: -1250                 # (close at end ÷ close at decision_date − 1), whole basis points, half up
reasons: [...]                   # as F2
curated: { ... }                 # as F2 (reflections)
reviewed: false                  # true only after the owner's review
```

**Build-time rules** (the event tool enforces them; the loader re-checks those that need no network):

| Rule | Check |
| --- | --- |
| Every `context` and `outcome` sentence cites at least one source | Loader |
| No hindsight: every source cited by `context` has `published_at` ≤ `decision_date` | Loader |
| Excerpts are exact | Event tool fetches each URL with the safe fetcher rules and finds the excerpt with the shared span rule; failure stops the build |
| Context and outcome sentences pass the recommendation filter and contain no person label | Loader |
| Closes cover the window, are positive whole VND, dates ascending | Loader |
| `return_bp` matches the closes at `decision_date` and at the last session | Loader |
| Official cross-check: the closes at `decision_date` and at the last session equal the exchange's published close. When a corporate action falls inside the window, the window is moved or the event is dropped, unless the owner accepts the adjusted series with `corporate_actions` filled | Event tool, recorded in `checks` |
| Only `reviewed: true` events load in production | Loader |

Primary sources (regulator, exchange, depository, issuer) and press sources may both be cited; each source shows its kind. This library is separate from the text check (F3/F4), where press alone never decides a verdict.

## Event tool

`tools/events/` (development only, never imported by the app):

1. **Prices:** `fetch_prices.py <ticker> <decision_date>` downloads daily adjusted closes for the window with `vnstock` (a dependency of the `tools` group only) and writes them into the event file with the provider name.
2. **Official check:** the closes at the decision date and at the last session are compared with the exchange's end-of-day statistics page (HOSE “Thống kê cuối ngày”, HNX daily statistics) and recorded in `checks` with the page URL. A mismatch stops the build.
3. **Excerpts:** `check_sources.py <event>` fetches every source and verifies each excerpt.
4. **Draft text:** an agent or the owner writes `context`, `outcome`, `reasons` and `curated` from the excerpts only. Any AI used for drafting is opt-in and within caps; the draft is not trusted until review.
5. **Review:** the owner reads every sentence against its excerpt and sets `reviewed: true`.

Price data is fetched once per event and stored in the repository; the running app never calls a price provider. Its data rights are recorded in ARCHITECTURE §13 (SPEC §9).

## Screen

`#/event/<id>`, reached from the path (F9).

1. **Header:** company name, ticker, exchange, `event.real_label` (“Sự kiện có thật”) and `event.note` (SPEC §7).
2. **Before:** the `context` sentences, each with its source chips (publisher, kind, date). A chip opens the excerpt and the link (`https:` only, `rel="noopener noreferrer"`). A line chart of the closes up to `decision_date`, with no axis labels that suggest targets.
3. **Decision:** budget and choice exactly as F2 (wait, decline, allocate).
4. **After:** shown only after a valid choice. The full chart with the decision date marked, the price at the decision date and at the last session, the change (`formatPct`) and the virtual outcome: allocated amount × (1 + `return_bp`), total = budget + allocation × `return_bp`. Then the `outcome` sentences with their sources and `event.historical` (SPEC §7). Wait and decline show zero exposure as F2 and still show what happened.
5. **Reason, reflection, lesson and quiz** as F2 and F9.

There is exactly one outcome (what happened), not favourable and adverse cases. Neither the screen nor any generated text says whether the decision was right, or what the price will do next.

## API

`GET /api/events` → list: id, title, level, topics, company, decision date, state (F9).

`GET /api/events/{id}` → the event without `curated`, `checks` and `reviewed`.

`POST /api/practice` and `POST /api/lessons` accept an event id as `scenario_id`. For an event the response's `consequences` has one `historical` block (`return`, `allocated_vnd`, `total_vnd`) instead of `favourable` and `adverse`; the maths and rounding are those of F2 with `return_bp` from the file.

## Acceptance tests

- [ ] The loader rejects an event with an uncited sentence, a context source published after the decision date, a gap in the closes, or a `return_bp` that does not match the closes.
- [ ] Production loads only reviewed events.
- [ ] The event tool fails on an excerpt that is not on its page (fixture page) and on an official close mismatch (fixture).
- [ ] The before view never shows a close after the decision date or an `outcome` sentence.
- [ ] Historical maths for fixture events matches the shared maths table in backend and browser.
- [ ] No generated lesson for an event names a company or ticker other than the event's own (F9 check 5).
- [ ] Every chip link is `https:` and opens with `rel="noopener noreferrer"`.
