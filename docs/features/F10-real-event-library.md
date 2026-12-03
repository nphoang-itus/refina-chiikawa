# F10 – Real-event library

**SPEC:** §1, §2, §3.2, §5, §7, §8, §9 · **Depends on:** F2 (practice engine), F9 (topics, lessons) · **Uses:** F4 text utilities and safe fetcher (build time only)

## Purpose

After the beginner lessons, let the user practise on things that really happened to listed Vietnamese companies: an official announcement, a company benefiting from a policy, a strategy change, a dispute or scandal. The user reads what was public on a past date, places a realistic order with virtual money for the next session, chooses when to sell, and sees what the order would have done against the exchange's real prices, after fees and tax. Every statement is traceable to a cited source. The library is built and reviewed before release; nothing about a real company is generated at runtime.

## Event content

One file per event in `content/events/<id>.yaml`, built by the event tool (below) and reviewed by the owner.

```yaml
id: event_xxx
title: "..."                     # neutral, no judgement of the company
level: basic                     # basic | advanced
topics: [topic_event_vs_price]   # F9 topic ids
habits: [buy_after_rise]         # optional: F9 habits this event speaks to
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
  source: "HOSE – Thống kê cuối ngày"   # exchange page the sessions come from
  source_url: "https://..."
  retrieved_at: "YYYY-MM-DDTHH:MM:SSZ"
  window: { before: 10, after: 20 }   # sessions *(content)*
  sessions:                      # official, unadjusted; from window.before to window.after
    - { date: "YYYY-MM-DD", reference: 25300, ceiling: 27050, floor: 23550,
        open: 25300, high: 25600, low: 25000, close: 25400 }   # whole VND
  corporate_actions: []          # must be empty: no dividend, split or rights issue inside the window
index:                           # optional market index for the same sessions (VN-Index, HNX-Index)
  name: "VN-Index"
  source_url: "https://..."
  closes: [{ date: "YYYY-MM-DD", close: 1100.25 }]
rules:                           # trading rules in force on decision_date, authored with a source
  lot: 100                       # shares per order
  ticks:                         # price step by price level
    - { from_vnd: 0, tick_vnd: 10 }
    - { from_vnd: 10000, tick_vnd: 50 }
    - { from_vnd: 50000, tick_vnd: 100 }
  settlement_sessions: 2         # bought shares can be sold from this many sessions after the buy session
  source: s9                     # a source entry stating these rules
fees:                            # illustrative, shown as such
  broker_bp: 15                  # per buy and per sell, of the order value
  sell_tax_bp: 10                # of the sell value
reasons: [...]                   # as F2
curated: { ... }                 # as F2 (reflections)
reviewed: false                  # true only after the owner's review
```

Prices are the exchange's own end-of-day statistics, not adjusted for later dividends or splits, so every stored session can be compared with the exchange page as it is. The return of the user's order is correct as long as no corporate action falls inside the window, which is why `corporate_actions` must be empty.

**Build-time rules** (for real events; the event tool enforces them; the loader re-checks those that need no network):

| Rule | Check |
| --- | --- |
| Every `context` and `outcome` sentence cites at least one source | Loader |
| No hindsight: every source cited by `context` has `published_at` ≤ `decision_date` | Loader |
| Excerpts are exact | Event tool fetches each URL with the safe fetcher rules and finds the excerpt with the shared span rule; failure stops the build |
| Context and outcome sentences pass the recommendation filter and contain no person label | Loader |
| Sessions cover the window exactly around `decision_date`, dates ascending, whole positive VND, `floor ≤ low ≤ open, close ≤ high ≤ ceiling` | Loader |
| No corporate action in the window: on HOSE and HNX every session's `reference` equals the previous session's `close`; on UPCOM, where the reference is the previous average price, the author checks the issuer's disclosures and the reviewer confirms | Loader (HOSE, HNX); review (UPCOM) |
| Sessions equal the exchange's published statistics | Event tool reads them from the exchange page named in `prices.source_url`; a page that does not return the ticker for a date stops the build |
| `rules.source` exists; `window.after` > `rules.settlement_sessions` | Loader |
| Only `reviewed: true` events load in production | Loader |

Primary sources (regulator, exchange, depository, issuer) and press sources may both be cited; each source shows its kind. This library is separate from the text check (F3/F4), where press alone never decides a verdict.

## Fictional events

A beginner lesson can be a **fictional event**: the same file shape, screen, order simulation and API as a real event, on invented data. It lives in `content/events/` with these differences:

```yaml
fictional: true
order: 4                 # position in the learning path, shared with scenarios (F2)
stage: 2                 # F9 stages
form: simple             # watch | simple | limit | full: the order form this lesson opens with
label: "Sự kiện hư cấu"
company: { name: "... (hư cấu)", ticker: "HCAT", exchange: HOSE }   # exchange = whose rules are imitated
sources:                 # invented; no url, no retrieved_at
  - { id: s1, publisher: "... (hư cấu)", kind: primary, published_at: "YYYY-MM-DD", excerpt: "..." }
prices:                  # authored; `source`, `source_url` and `retrieved_at` absent
  sessions: [...]
index: { name: "Chỉ số giả định", closes: [...] }   # optional, authored
rules: { lot: 100, ticks: [...], settlement_sessions: 2, band_bp: 700 }
```

| Rule | Check (loader) |
| --- | --- |
| Invented only | Company and publisher names carry the fictional label and are not in the issuer list or the real-event library; the ticker has four letters, so it cannot be a listed stock; no source or index has a URL |
| Same writing rules | Sentences cite a source, no hindsight, recommendation filter |
| Valid prices | As for real events, and every price is on its tick, every `reference` equals the previous `close`, and `ceiling`/`floor` are the reference ± `band_bp` rounded inward to the tick |
| Path | `order` and `stage` as F2; `topic` is the first of `topics` |
| Never mistaken for real | Not returned by `GET /api/events`; `GET /api/events/{id}` returns `fictional: true`, and the screen shows `event.fictional_label` and `event.fictional_note` (SPEC §7) in place of the real-event label, note and historical line, and `event.fictional_sim_note` (SPEC §7) in place of `event.sim_note` |

**Forms.** `watch` offers only `wait` and `decline`; the screen shows the context and chart and says buying comes in a later lesson (`event.watch_note`), and the server rejects `buy` with `422 choice_unavailable`. `simple`, `limit` and `full` are the order levels below: the lesson opens at its `form` whatever the user's level, and `event.order_more` raises it. Concept cards are shown as for real events. A source chip of a fictional event shows the excerpt without a link.

## Event tool

`tools/events/` (development only, never imported by the app):

0. **Discovery (optional, spends credit):** `discover.py run` grows the library ahead of time. It targets the level and habit cells learners are short of (F9 “Library demand”), then the thinnest ones. The model writes search queries, picks sentence numbers and judges the result; every context and outcome sentence is copied verbatim from a read page; titles name only the ticker and date; reasons and reflections are the neutral templates of `discover.yaml`. Code and the judge reject a candidate without a concrete event, without a related later development, with a sentence that does not stand alone, with a corporate action or gap in the price window, or duplicating an event; surviving excerpts are re-verified. Companies are HOSE issuers of the allowlist; press domains are read by this tool only. Survivors are `reviewed: false` drafts in `tools/events/pending/` (not committed). `discover.py show <id>` prints one for reading; `approve <id>`, run only after the owner has read it, re-checks it and moves it into `content/events/` as reviewed. Search and model calls are capped per run.
1. **Sessions:** `fetch_sessions.py <event>` reads each session of the window from the exchange's end-of-day statistics (HOSE “Thống kê cuối ngày”, HNX and UPCOM daily statistics) and writes `prices.sessions`, `source_url` and `retrieved_at`. Days without trading are skipped. No third-party price library is used.
2. **Index (optional):** the same tool writes `index` when the exchange publishes the index closes for those dates; otherwise `index` is left out.
3. **Excerpts:** `check_sources.py <event>` fetches every source and verifies each excerpt.
4. **Draft text:** an agent or the owner writes `context`, `outcome`, `rules`, `reasons` and `curated` from the excerpts only. Any AI used for drafting is opt-in and within caps; the draft is not trusted until review.
5. **Review:** the owner reads every sentence against its excerpt, checks `rules` and `corporate_actions`, and sets `reviewed: true`.

Prices are fetched once per event and stored in the repository; the running app never calls an exchange or price provider. Their data rights are recorded in ARCHITECTURE §13 (SPEC §9).

## Order simulation

The decision is an order for the first session after `decision_date` (called D+1). The rules are simplified and the screen says so (`event.sim_note`, SPEC §7; `event.fictional_sim_note` for a fictional event): they use the session's real open, high, low and close, and ignore volume and queue position.

**Budget.** Virtual cash from the event presets 20,000,000 · 50,000,000 (default) · 100,000,000 VND *(config)*, or a custom whole amount from 10,000,000 to 1,000,000,000 *(config)*.

**Choice.** `wait` and `decline` place no order (zero exposure, as F2) and still show what happened. `buy` places one order:

| Field | Rule |
| --- | --- |
| Shares | A positive multiple of `rules.lot` |
| Order type | `LO` (limit, with a price) or `ATO` (at the opening price) |
| LO price | Within D+1's `floor`–`ceiling` and on the tick for its price level |
| Cash check | shares × (LO price, or D+1 `ceiling` for ATO) + buy fee ≤ budget; otherwise `422 insufficient_cash` |

**Order levels.** A beginner should not meet lots, ticks, bands, settlement and fees all at once. The order form has three levels; code sets the user's level from mastery (F9) and the user can always raise it on the screen with `event.order_more` (“Thêm tuỳ chọn lệnh”). Nothing is locked, and every level sends the same `order` to the API, so the rules below apply unchanged.

| Level | Default when *(config)* | What the user sets | What the app sets |
| --- | --- | --- | --- |
| `simple` | Otherwise | An amount of virtual money | The most whole lots the amount covers at D+1's `ceiling` plus the buy fee, an `ATO` buy, and an `ATC` sell in the last session |
| `limit` | `topic_lot_and_tick` and `topic_price_band` are `understood` | Shares, `LO` or `ATO`, the price | An `ATC` sell in the last session |
| `full` | Also `topic_fees_tax_settlement` is `understood` | Shares, buy order, sell session and sell order | – |

At `simple` the screen shows the computed shares and the cash they need before the user confirms; an amount below one lot shows `event.amount_too_small`. The result screen is the same at every level, and explains in fixed copy what the app chose for the user (`event.auto_buy`, `event.auto_sell`).

**Concept introductions.** The first time a level shows a concept the user has not met (lots and ticks, the price band, settlement, fees and tax, a locked session in the result), a short card explains it before the order: two or three sentences of fixed copy (`concept.<id>.body`) and one check question from the topic file's `check` entry, answered in the browser and not counted toward mastery. Each concept belongs to one order topic *(config)*:

| Concept | Topic | Shown |
| --- | --- | --- |
| `lot_and_tick` | `topic_lot_and_tick` | Before an order at `limit` or `full` |
| `price_band` | `topic_price_band` | Before an order at `limit` or `full` |
| `settlement` | `topic_fees_tax_settlement` | Before an order at `full` |
| `fees_tax` | `topic_fees_tax_settlement` | Before an order at `full` |
| `locked_session` | `topic_price_band` | On the result when the buy or sell met a locked session |

A concept counts as met once its topic is no longer `new` (F9), so no browser storage is needed; in one page session a card is shown once. Each term on the order and result screens (`lô`, `bước giá`, `giá tham chiếu`, `trần`, `sàn`, `ATO`, `ATC`, `LO`, `T+2`) has a short explanation on hover or tap (`glossary.<term>`).

**Buy fill on D+1.** ATO fills at `open`. LO at price P: P ≥ `open` → fills at `open`; `low` ≤ P < `open` → fills at P; P < `low` → not filled, the order expires and the cash is unchanged (`event.not_filled`).

**Sell.** After a filled buy the user picks a sell session S from the buy session + `rules.settlement_sessions` to the last session, and an order type: `ATC` (fills at S's `close`) or `LO` at price P within S's band and tick (P ≤ `open` → fills at `open`; `open` < P ≤ `high` → fills at P; P > `high` → not filled). An unfilled sell, or no sell, is valued at the last session's close as an estimate (`event.mark_note`) with the sell fee and tax that a sale at that close would cost.

**Locked sessions.** Volume is not stored, so a session that traded only at its limit is recognised from its prices. A session locked at its ceiling (`low` = `ceiling`) had almost no sellers: a buy in it is not filled (`event.locked_ceiling`). A session locked at its floor (`high` = `floor`) had almost no buyers: a sell in it is not filled (`event.locked_floor`) and the position is valued as an unfilled sell.

**Money.** All amounts whole VND, exact decimal arithmetic, each fee and tax rounded half up on its own:

```
buy_value   = shares × buy_price          buy_fee  = buy_value × broker_bp / 10000
sell_value  = shares × sell_price         sell_fee = sell_value × broker_bp / 10000
sell_tax    = sell_value × sell_tax_bp / 10000
cash_end    = budget − buy_value − buy_fee + sell_value − sell_fee − sell_tax
profit      = cash_end − budget           profit_pct = profit ÷ (buy_value + buy_fee), one decimal, half up
```

The index change over the same sessions is shown beside the result when `index` exists.

## Screen

`#/event/<id>`, reached from the path (F9).

1. **Header:** company name, ticker, exchange, `event.real_label` (“Sự kiện có thật”) and `event.note` (SPEC §7). The company is named before the decision.
2. **Before:** the `context` sentences, each with its source chips (publisher, kind, date). A chip opens the excerpt and the link (`https:` only, `rel="noopener noreferrer"`). A line chart of the closes up to `decision_date`, with D+1's floor–ceiling band beside it (known before that session opens). No price axis or gridlines that could read as levels or targets; dates on the time axis; each session's date, close and change from the previous close on hover, tap or arrow keys; a table of the same sessions for screen readers.
3. **Order:** budget, then `buy`, `wait` or `decline`. For `buy`, the fields of the user's order level (“Order levels”), with any concept card first: at `simple` an amount and the computed shares; from `limit` D+1's reference, ceiling, floor and tick shown before input, shares, order type and price; the cash needed including the fee. Invalid input shows why (lot, band, tick, cash), with no default that pushes buying.
4. **Fill:** whether the buy filled, at what price and why, using D+1's open, high and low.
5. **Sell:** at `full`, the sessions the user can sell in, marked from the settlement session; sell order type and price; the fill and why. Below `full`, the automatic `ATC` sell in the last session and why.
6. **Result:** the full chart as open–high–low–close bars (hollow when the close is at or above the open, filled when below; never green or red), with a short key, the buy, settlement and sell sessions marked, the user's own buy and sell prices as labelled lines, the market index as a second line rebased to the stock's close on the decision session when `index` exists, the same hover, tap, keyboard and table access as the before chart, the money table above, the index change when present, then the `outcome` sentences with their sources and `event.historical` (SPEC §7). Wait and decline show zero exposure as F2 and still show what happened.
7. **Reason, reflection, lesson and quiz** as F2 and F9.

Neither the screen nor any generated text says whether the decision was right, or what the price will do next.

## API

`GET /api/events` → list of real events only: id, title, level, topics, company, decision date, state (F9). Fictional events are listed by `GET /api/path` as beginner lessons.

`GET /api/events/{id}` → the event without `curated` and `reviewed`, plus the event budget rules and `concepts`: for each concept above, `{ "id", "topic_id", "check" }`, where `check` is the topic's check question with each option's `correct` flag and explanation (it is answered in the browser and never graded or counted, so the answer may be sent).

`POST /api/practice` and `POST /api/lessons` accept an event id as `scenario_id` with an `order` instead of `allocation_vnd`:

```json
{ "choice": "buy", "virtual_budget_vnd": 50000000,
  "order": { "shares": 300, "buy": { "type": "LO", "price_vnd": 25300 },
             "sell": { "date": "YYYY-MM-DD", "type": "ATC" } } }
```

`sell` may be `null`. For `wait` and `decline`, `order` is `null`. The response's `consequences` has one `historical` block: buy fill (filled, date, price), sell fill (filled, date, price, or the estimate), each fee and tax, `cash_end`, `profit`, `profit_pct`. The browser computes the same values for immediate display; the server result is authoritative. Validation errors: `invalid_lot`, `invalid_price`, `invalid_sell_date`, `insufficient_cash` (422).

## Acceptance tests

- [ ] The loader rejects an event with an uncited sentence, a context source published after the decision date, a gap or out-of-order session, a session outside its own band, or a HOSE/HNX reference that differs from the previous close.
- [ ] Production loads only reviewed events.
- [ ] With fake providers, discovery keeps a passing candidate as an unreviewed verbatim draft, filters each failing one with its code, follows demand when choosing targets, and only `approve` adds a draft to the library.
- [ ] The loader rejects a fictional event with a source URL, a three-letter ticker, a real issuer name, a price off its tick or band or a broken reference chain; a `watch` event rejects `buy`; fictional events never appear in `GET /api/events`.
- [ ] The event tool fails on an excerpt that is not on its page (fixture page) and on an exchange page without the ticker for a date (fixture).
- [ ] Order validation rejects a non-lot quantity, a price outside the band or off the tick, a sell before settlement and an order above the cash.
- [ ] Fill rules for LO and ATO buys and LO and ATC sells, including ceiling- and floor-locked sessions, fees, tax and rounding match a shared table in backend and browser (`shared/maths_cases.json`).
- [ ] The before view never shows a session after the decision date or an `outcome` sentence.
- [ ] No generated lesson for an event names a company or ticker other than the event's own and those in its cited sentences (F9 check 5).
- [ ] Every chip link is `https:` and opens with `rel="noopener noreferrer"`.
- [ ] The order level follows mastery for fixed fixtures; `event.order_more` raises it; at `simple` the computed shares are the most whole lots within the amount at the ceiling plus fee, and the request equals an `ATO` buy with an `ATC` sell in the last session (rows in `shared/maths_cases.json`).
- [ ] A concept card appears before an order that shows its concept while the concept's topic is `new`, at most once per page session, and not after the topic has an answer.
