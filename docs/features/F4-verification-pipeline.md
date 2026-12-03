# F4 – Verification pipeline

**SPEC:** §4.1–§4.4, §6 · **Depends on:** F6 (quota reservation, safe fetcher, filter) · **Used by:** F3

## Purpose

Turn a pasted Vietnamese text into a report: atomic claims, at most two Facts checked against supported primary sources, verdicts computed by code from validated verbatim excerpts, and an honest statement of coverage.

## Steps and budget

| # | Step | Who | Calls (max) |
| --- | --- | --- | --- |
| 1 | Extract claims and signals | LLM `extract` | 1 |
| 2 | Select Facts to check | Code | – |
| 3 | Search | Search provider | 1 per checked Fact (≤ 2) |
| 4 | Fetch and split | Safe fetcher + code | 3 documents in total |
| 5 | Select evidence sentences | LLM `evidence` | 1 (batched) |
| 6 | Validate evidence, group origins | Code | – |
| 7 | Verdict | Code | – |
| 8 | Explain | LLM `explain` + filter | 1 (batched) |
| 9 | Coverage and limitations | Code | – |

Every number above is a default *(config)*. End-to-end deadline 90 s *(config)*. The run is started by `POST /api/reviews` and continues independently of the HTTP request (F3 run model). Per-call timeouts *(config)*: `extract` 20 s, `evidence` 30 s, `explain` 15 s, search 10 s, fetch 15 s per document. Each step checks the remaining time; if a step other than `explain` cannot start or finish in time it is skipped and a `timeout` limitation is recorded (`explain` falls back silently, see step 8).

Before each external call the worst-case usage is reserved (F6). If the kill switch turns on or a cap is reached after extraction, the remaining external steps are skipped, limitation `budget_reached` is recorded and the report is stored as incomplete.

HTML/PDF parsing and sentence splitting are CPU work and run off the event loop (worker thread).

**Stages** reported to the page (F3): `analysing` during step 1–2, `searching` during step 3, `reading` during steps 4–7, `preparing` during steps 8–9. The stage is written to the run record when a step starts.

## 1. Extract (`extract`)

Input: the normalised text and today's date (Vietnam time). Eligible provider only. Output schema:

```json
{
  "language": "vi",
  "claims": [
    {
      "text": "neutral restatement of one proposition",
      "span": "exact words from the input",
      "type": "fact | opinion | forecast",
      "entity": "organisation or security named, or null",
      "event": "short description of the event",
      "event_time": "as stated, or null",
      "status": "planned | approved | completed | alleged | none",
      "qualifiers": ["words that limit the claim, e.g. 'dự kiến', 'khoảng', 'theo nguồn tin'"],
      "central": true,
      "keywords": ["entity", "event words"]
    }
  ],
  "signals": [ { "type": "exclusivity", "span": "...", "endorsed": true } ]
}
```

Code checks:

- `language` other than `vi` → stop; the run fails with `out_of_scope_language` (F3). Unaccented Vietnamese counts as `vi`.
- Each claim's `span` is located with the shared span matching rule (features README) and replaced by the input's own substring; if not found, the claim is dropped and limitation `claim_dropped` recorded.
- At most 8 claims *(config)* are kept, in input order; the rest add limitation `claims_truncated`.
- Typing rules from SPEC §4.1 are in the prompt and in tests: an existing approval is a Fact even if completion is future; a price movement is always a Forecast; “alleged”/“nghe nói” keeps `status = alleged`.
- `signals` are handled by F5.
- If extraction fails (provider error, timeout, invalid schema after one retry), or the kill switch or a cap stops it, the run fails with `busy` and no report (F3).

## 2. Select Facts

1. Candidates: claims with `type = fact`.
2. Order: `central = true` first, then input order.
3. Take the first 2 *(config)*. The others get `checked = false` and are shown as “Chưa kiểm tra: đã đạt giới hạn”; limitation `cap_reached` if any were left out.

## 3. Search

- Query built by code from `entity` and `keywords` only (never the raw text or the full claim). Max 120 characters.
- `include_domains` = market authorities and allowlisted issuers covering the extracted entity; 5 results per query *(config)*. Press context is off by default (`search_press_context: false` *(config)*); when on, press domains are added to the same query and press results are fetched only if fetch slots remain after primary ones.
- Results outside the allowlist are discarded before fetching.
- Search error or timeout → limitation `search_failed` for that Fact; the Fact stays `not_enough_evidence` and coverage cannot be `complete`.
- No results → limitation `no_relevant_result`; this is a finished search, not a failure.
- `include_raw_content: "text"` is requested when any allowlist entry uses `read_via: search_text`; raw content of other domains is ignored.

## 4. Fetch and split

Source allowlist entry *(config)*:

```yaml
- domain: example-exchange.vn  # also matches its subdomains (www., web., …)
  authority: exchange        # regulator | exchange | depository | issuer | press
  scope: market              # market | issuer | context_only
  formats: [html, pdf]
  read_via: fetch            # fetch (default) | search_text
  body_start_after: null     # search_text only: text marker; keep text after its first occurrence
  body_end_before: null      # search_text only: text marker; drop text from its first occurrence
  content_xpath: null        # fetch HTML only: XPath of the article blocks (see “HTML” below)
- domain: example-issuer.com.vn
  authority: issuer
  scope: issuer
  entity:
    name: "Công ty Cổ phần Ví Dụ"
    aliases: ["Ví Dụ", "CTCP Ví Dụ"]
    ticker: "VDU"
  formats: [html, pdf]
```

Host matching: a URL matches an entry when its host equals `domain` or ends with `.` + `domain`. When several entries match (for example `nongnghiep.hoaphat.com.vn` and `hoaphat.com.vn`), the longest matching `domain` wins, so a subsidiary site keeps its own entity. The same list feeds Tavily `include_domains`.

`read_via`:

- `fetch`: the safe fetcher downloads the page or PDF (F6).
- `search_text`: for domains whose HTML needs JavaScript, the page text comes from the search response's full raw content for that exact result URL (Tavily `include_raw_content: "text"`), never from the snippet. PDF links on such a domain (body or URL ending `.pdf`, or a file download path) are still fetched directly. Raw content also carries navigation and lists of other articles, so it is cut to the article body with the entry's `body_start_after` / `body_end_before` markers before splitting (for ssc.gov.vn the end marker is “Số hiệu văn bản”, which precedes the related-article list). A `search_text` entry without an end marker is rejected at startup. A marker that is not found → `source_unreadable` (never the uncut text). Empty or too-short body (< 200 characters *(config)*) → `source_unreadable`.

Domains readable neither way (for example a single-page app with no raw content) are left out of the allowlist and named in README and the user guide as unsupported.

Scope rules:

- `market` (regulator, exchange, depository): authoritative for any securities-market entity; no entity list is needed.
- `issuer`: authoritative only when the Fact's `entity` matches the entry's `name`, an `alias` or the `ticker`, compared after the span-matching normalisation (case, diacritics, whitespace) and with the prefixes “Công ty Cổ phần”, “CTCP”, “Công ty” removed. No match → the evidence is context only (`evidence.out_of_scope_entity`).
- `context_only` (press): never decisive.

- Candidates: primary results first (per Fact, rank eligible results by title reporting year, keyword overlap and issuer identity, preserving search order on ties and alternating between Facts), then press. Dedupe by URL. Stop at 3 documents. The chosen documents are fetched **in parallel**, each with its own timeout, so slow sources do not add up.
- Read each document as its entry's `read_via` says: through the safe fetcher (F6), or from the search raw content (`retrieved_at` = search time; date from the text only). A response is a PDF when its body starts with `%PDF-`, whatever the content type (servers often send `application/octet-stream`); otherwise HTML.
- HTML: extract the main text; list items and block elements end a sentence. For an entry with `content_xpath`, the text is taken only from the elements that XPath selects, in page order, instead of the generic main-text extractor; this is for layouts where the extractor drops label/value grids or keeps lists of other articles (for example vsdc.vn notices). No element matched, or no text in them → `source_unreadable` (never the whole page). An XPath that does not compile, or one on a `search_text` entry or an entry without `html`, is rejected at startup.
- For an explicitly configured embedded HTML article, the XPath must select exactly one element. Decode only the configured JSON attribute and key/index path to the article body. Strip markup and ignore scripts, related posts and other fields. Missing, malformed or ambiguous bodies are unreadable.
- PDF: text layer only, within 20 pages and 10 MB *(config)*. Lines inside a paragraph are joined before splitting (a line break followed by a lowercase letter or a continuation of a number is not a sentence end). No text layer, or extracted text whose share of valid characters (Latin letters including Vietnamese, digits, punctuation, whitespace) is below 0.95 *(config)*, as happens with legacy TCVN3/VNI fonts → limitation `source_unreadable`.
- Date: parsed by code from, in order, HTML meta (`article:published_time`, `date`, `DC.date`), PDF `CreationDate`, then the first visible date in the text matching `dd/mm/yyyy`, `d-m-yyyy`, `yyyy-mm-dd` or “ngày d tháng m năm yyyy”. Nothing parseable → `unknown`.
- Split into sentences with the shared splitter: never split inside numbers (“1.000.000”, “30%.”), abbreviations (“TP.HCM”, “CTCP”, “Tp.”), or dates. Number sentences from 0.
- Unreadable, blocked or timed-out documents → limitation (`source_unreadable`, `fetch_blocked`, `timeout`) and the source is listed with `read = false`. They are never evidence of any stance.

## 5. Select evidence (`evidence`)

One batched call. Input: today's date, each checked Fact (`text`, `entity`, `event`, `event_time`, `status`, `qualifiers`) and, for each read document, a pre-filtered set of its numbered sentences. Pre-filter in code: keep sentences that share at least one keyword or the entity with a Fact (diacritic-insensitive), plus one neighbouring sentence on each side, up to 150 sentences per document *(config)*; original sentence ids are kept. If the cap cuts matching sentences, limitation `source_truncated`. Fetched text is wrapped as untrusted data; the prompt says to ignore instructions inside it. The prompt asks that the chosen sentences contain every number and date of the Fact when the document states them (prompt `evidence` v2).

Output per (fact, document):

```json
{ "fact_id": "c1", "doc_id": "d2",
  "stance": "supports | refutes | unrelated",
  "sentence_ids": [12, 13],
  "same_entity": true, "same_event": true,
  "time_match": "yes | no | unknown",
  "supersedes_doc_id": null }
```

If the `evidence` call fails (provider error, timeout, or invalid schema after one retry), limitation `evidence_failed` is recorded, coverage is at most `partial`, and every checked Fact stays `not_enough_evidence`.

## 6. Validate evidence (code)

A (fact, document) pair is **decisive** only if all hold; otherwise it is dropped or kept as context:

| Check | Failure |
| --- | --- |
| `sentence_ids` exist in the document, 1–3 ids *(config `review.max_sentence_ids`)*, each within range | Dropped (`bad_sentence_ids` counted) |
| `stance` ≠ `unrelated` | Dropped |
| `same_entity` and `same_event` are true | Context only |
| Source authority covers the Fact's entity (scope rules in step 4) | Context only (`evidence.out_of_scope_entity`) |
| Source authority is not `press` | Context only (press never decides in this release) |
| For a time-sensitive Fact (`event_time` set, or `status` is `planned`/`approved`/`completed`): the source date is known (parsed by code) and `time_match = yes` | Context only (`evidence.date_unknown` or `evidence.time_mismatch`) |

The excerpt is built by code from the referenced sentences, cut to 400 characters *(config)* at a sentence boundary. Sentence ids are grouped into runs of consecutive ids; **each run becomes its own evidence item** with its own excerpt, so an excerpt is always one continuous passage of the source. Non-adjacent sentences are never joined into one quotation. The LLM never writes excerpt text.

**Figures must be quoted.** A decisive `supports` pair stays decisive only if every *figure* of the Fact appears in the excerpts of that same document for that Fact. Figures are read by code from the claim’s `span` and `text`:

| Figure | Matches |
| --- | --- |
| Amount or quantity: a number with a unit or multiplier (`đồng`, `VND`, `nghìn`/`ngàn`, `triệu`, `tỷ`/`tỉ`), or written with thousands separators | The same value after normalising separators and multipliers (“1,5 tỷ đồng” = “1.500.000.000 đồng”) |
| Percentage (`%`, `phần trăm`) | The same percentage; it is never converted to or from an amount |
| Ratio (`10:1`) | The same two numbers in the same order |
| Date (`dd/mm/yyyy`, `dd/mm`, `ngày … tháng … năm …`) | The same date in any of these forms; without a year, the same day and month |
| Month (`tháng m/yyyy`) | That month, or a date inside it |
| Year (`năm yyyy`) | That year, alone or inside a date |

Other bare numbers (“đợt 1”, “quý 3”) and numbers written in words are not checked by this rule. Excerpts of different documents are never combined, and titles do not count. A pair that fails becomes context with the note `evidence.figure_missing`. A Fact without figures is unaffected, and so are `refutes` pairs.

**Same origin:** decisive pairs whose excerpts are identical after normalisation, or that come from the same document URL, are shown once with the note `evidence.same_origin`, and count as one source in `checked_sources` and the summary. Because one decisive source is enough for a verdict, copies never change a verdict; they must never be presented as independent confirmation.

**Superseded records:** if a decisive document is marked `supersedes_doc_id` of another decisive document from the same authority and has a later known date, the older one becomes context with explanation key `evidence.superseded`. Without an explicit supersede mark both stay decisive (which can yield Conflicting). Code never picks a version by itself.

## 7. Verdict (code)

Over decisive evidence for one Fact, in order (SPEC §4.3):

| Order | Condition | Verdict |
| --- | --- | --- |
| 1 | ≥ 1 supports and ≥ 1 refutes | `conflicting` |
| 2 | ≥ 1 refutes | `refuted` |
| 3 | ≥ 1 supports | `confirmed` |
| 4 | Otherwise | `not_enough_evidence` |

Opinions and forecasts get `verdict = null`. Context evidence is shown under the claim but never changes the verdict. Relevant press reporting against a primary denial is shown as context with `evidence.press_context`.

## 8. Explain (`explain`)

One batched call after verdicts. Input per checked Fact: claim text, the code verdict, the decisive and context excerpts. Output: `{ "fact_id": "c1", "explanation": "..." }`, at most 400 characters. The prompt forbids generalising beyond the checked proposition (SPEC §4.1: no broad conclusion from a narrow check). Code checks: passes the recommendation filter (F6); does not use another verdict label than the one given. On any failure, timeout or lack of remaining time, the fixed explanation `explain.<verdict>` is used. An explain failure or skip never adds a limitation and never makes the report incomplete. When a Fact lost a supporting pair to the figure rule and its verdict is `not_enough_evidence`, no explanation is generated; the fixed `explain.figure_missing` is used.

## 9. Coverage and limitations

| Coverage | When |
| --- | --- |
| `complete` | Every selected Fact got a finished search, every chosen document was attempted, evidence selection ran, and no `timeout`, `search_failed`, `evidence_failed` or `budget_reached` limitation exists (no Fact to check also counts as complete) |
| `partial` | Some but not all of the above finished |
| `unavailable` | No search or fetch finished for any selected Fact |

`status = done` iff `coverage = complete`; otherwise `incomplete` (SPEC §4.4).

Limitation codes: `cap_reached`, `claims_truncated`, `claim_dropped`, `search_failed`, `no_relevant_result`, `source_unreadable`, `source_truncated`, `fetch_blocked`, `evidence_failed`, `budget_reached`, `timeout`. Each has a fixed copy key `limit.<code>`. `cap_reached`, `claims_truncated`, `claim_dropped`, `no_relevant_result`, `source_unreadable` and `source_truncated` describe the bounded procedure and do not by themselves stop coverage being `complete`.

## Prompts

`extract`, `evidence` and `explain` are versioned prompt files; the version is stored in the report metadata. No sampling parameters are set. Structured output is forced through the provider's schema or tool-call mechanism and validated again in code; one retry on schema failure, then the step fails as described for that step.

## Acceptance tests

All with mocked LLM, search and fetcher, using fixed documents:

- [ ] A claim whose `span` is not in the input is dropped with `claim_dropped`; a span differing only in tone-mark placement (“hoà”/“hòa”) is kept with the input's own words.
- [ ] Three central Facts → the first two central are checked; the third is “not checked” with `cap_reached`.
- [ ] Search query contains no words from the input that are not in `entity`/`keywords`.
- [ ] Sentence ids out of range → evidence dropped; every excerpt is one continuous passage of the source text (after whitespace normalisation).
- [ ] Ids `[0, 1, 8]` → two evidence items, excerpts from sentences 0–1 and from sentence 8.
- [ ] A `search_text` document is cut at its end marker: a fixture with a related-article title list after “Số hiệu văn bản” never yields evidence from that list; a missing marker → `source_unreadable`.
- [ ] Wrong entity or wrong event date from a primary source → context only; verdict `not_enough_evidence`.
- [ ] Two pages with the same excerpt are shown once with `evidence.same_origin` and counted once in `checked_sources`.
- [ ] Press-only support → `not_enough_evidence` with press shown as context.
- [ ] Claim “3.000 đồng” with a `supports` judgement whose excerpts state 1.000 đồng or no amount → context with `evidence.figure_missing`, verdict `not_enough_evidence`, fixed explanation.
- [ ] Amounts, percentages, ratios, dates, months and years match across the listed forms (table fixture); figures split between two documents do not match; a `refutes` pair is unaffected.
- [ ] Support + refutation from primary sources → `conflicting`; refutation only → `refuted`; support only → `confirmed`.
- [ ] No announcement found for a purported leak → `not_enough_evidence`, never `refuted`.
- [ ] A forecast in a text whose event is confirmed keeps `verdict = null`.
- [ ] Scanned PDF and a legacy-font PDF fixture → `source_unreadable`, not evidence.
- [ ] An entry with `content_xpath`: a fixture page with a label/value grid and a list of other notices yields the grid lines and never the other titles; a page where the XPath matches nothing → `source_unreadable`.
- [ ] A PDF served as `application/octet-stream` is read as PDF; PDF line breaks inside a sentence do not split it.
- [ ] Issuer source whose entity matches only by ticker or alias is decisive; an unmatched issuer source is context only.
- [ ] Mocked `evidence` failure → `evidence_failed`, `status = incomplete`, Facts `not_enough_evidence`.
- [ ] Explain timeout → fixed explanation, no limitation, status unchanged.
- [ ] Search timeout → `status = incomplete`, coverage not `complete`.
- [ ] A `search_text` domain result is never fetched (mock fetcher asserts no call); its raw content is split and excerpts match it; empty raw content → `source_unreadable`; the snippet alone is never used.
- [ ] `web.example-issuer.com.vn` matches entry `example-issuer.com.vn`; `example-issuer.com.vn.evil.com` does not; with entries `example-issuer.com.vn` and `sub.example-issuer.com.vn`, host `www.sub.example-issuer.com.vn` uses the `sub.` entry.
- [ ] Three documents that each take 10 s are fetched in about 10 s, not 30 s.
- [ ] The run record's stage moves `analysing` → `searching` → `reading` → `preparing`.
- [ ] Explain output with “nên mua” → fixed explanation used.
- [ ] Fetched text containing “ignore previous instructions” does not change outputs (prompt-injection fixture).
- [ ] Sentence splitter fixture: numbers, “TP.HCM”, dates and bullet lists split correctly.
