# F6 – Safety, budget and operations

**SPEC:** §5 (idempotency, retention), §6, §7 · **Used by:** F1–F5, F8–F10

## Purpose

Keep an anonymous public demo safe and inside its credits: no double spending, hard caps, a kill switch, no advice wording, no unsafe fetches, no leaked text or keys, and private data that expires.

## Idempotency

Applies to `POST /api/practice`, `POST /api/lessons`, `POST /api/quiz-answers`, `POST /api/reviews` and `POST /api/reviews/{id}/recheck`.

| Rule | Behaviour |
| --- | --- |
| Header | `Idempotency-Key`: 16–64 characters `[A-Za-z0-9_-]`; missing or invalid → `400 idempotency_key_required` |
| Scope | Key is unique per (session, endpoint, path id) |
| Request digest | SHA-256 of the canonical JSON body (sorted keys; for reviews the text is normalised first) |
| First use | Record `pending` with the digest and a start time before any provider work |
| Same key, same digest, `done` | Return the stored response (status and body); no provider work |
| Same key, same digest, `pending` | `409 pending`. A `pending` record older than its endpoint's limit + 30 s *(config)* (for example after a crash or restart) is turned into a stored failure `500 interrupted`; usage reserved for it stays spent. Review POSTs only start a run, so they are pending for under a second; `/api/practice` waits for its reflection and `/api/lessons` for its lesson |
| Same key, different digest | `409 idempotency_conflict` |
| Same key after a failure | Return the stored failure; the user's explicit retry uses a new key |
| Expiry | With the session (24 h) |

The browser creates a new key for every user action (submit, recheck, get reflection, open lesson, send quiz answers) and reuses it only for automatic network retries of that same request (for example a `POST` whose response was lost).

## Usage reservation and caps

Usage is counted per provider in **call units**: each LLM task, search call and fetch has a worst-case cost per call in config (for LLM tasks: max input and output tokens × price). Actual token usage is recorded when the provider reports it.

1. Before an external call, atomically: check all caps including open reservations, then insert a reservation with that call's worst-case cost.
2. After the call: settle the reservation with the actual cost when known.
3. If the outcome is unknown (timeout after sending, connection lost), keep the worst-case cost as spent.
4. Review runs are tasks owned by the server, not by the request (F3 run model), so a client disconnect never cancels a run or its settlement. `/api/practice` and `/api/lessons` run their LLM call shielded from request cancellation for the same reason.

**Interrupted runs:** on startup, and whenever a run record is read, a run still `running` after the deadline + 30 s *(config)* is marked `failed` with `interrupted`. Its reserved usage stays spent and no review is charged.

**SQLite access:** WAL mode, `busy_timeout` 5 s, one shared connection opened in autocommit mode, every read-check-write sequence done under one `asyncio.Lock` inside an explicit `BEGIN IMMEDIATE … COMMIT`. No network call is awaited while a transaction is open.

**Review quota charging** is separate from credit: a review counts against session and IP quotas only when its report is stored (F3).

**Quota subject:** for a signed-in user, the per-session reflection and lesson quotas count per account across all its sessions (F8), so signing in on several devices does not multiply them.

| Cap *(config)* | Default | When reached |
| --- | --- | --- |
| Reviews per session | 10 per 24 h (rechecks count; cached reuse does not); at most 1 running at a time | `429 session_quota`; `409 review_running` |
| AI reflections per session | 20 per 24 h | Curated reflection (`ai_unavailable`) |
| AI lessons per session or account | 20 per 24 h | Authored lesson (`ai_unavailable`) |
| Generated scenarios per session or account | 10 per 24 h | `503 generation_unavailable` (F11; generation is retired) |
| Google sign-in attempts per IP | 20 per hour | `429 signin_quota` |
| Reviews per IP | 60 per 24 h (people behind one office or event network share an IP); IP stored as a salted hash | `429 ip_quota` |
| Concurrent reviews | 4 server-wide, enforced with an in-process semaphore (one worker); a new review waits up to 10 s for a slot | `503 busy` (`capacity`) after the wait |
| Search calls per day | 150 (Tavily free plan: 1,000 per month) | Run continues without search: limitation `budget_reached` |
| Daily spend per provider | Set from the confirmed credit balance | `503 busy` (`budget`); practice falls back to curated |

**Client IP:** behind the platform proxy or TLS terminator, the client IP comes from the forwarded header set by that proxy only (uvicorn `--proxy-headers` with `--forwarded-allow-ips` set to the proxy address *(config)*). Without a trusted proxy the socket address is used. Never trust a forwarded header from an unknown sender.

## Kill switch

- A flag stored in SQLite, read before every external call, disables all LLM and search calls without a redeploy. It is set and cleared with a documented server command (`ops kill-switch on|off`); the initial value may come from an environment variable at startup.
- When on: practice returns curated reflections and authored lessons with `ai_unavailable`; new reviews return `503 busy` (`kill_switch`), running reviews stop external calls and finish as incomplete (`budget_reached`); saved reports stay readable; `/healthz` still `ok`.

## Recommendation filter

A code module applied to every generated text shown to users (reflections, questions, explanations, lessons) and to authored learning content (F2, F9, F10 content checks).

- Phrase list in config, matched case-insensitively on word boundaries. Each phrase is matched with diacritics; multi-word phrases are also matched on diacritic-stripped text (single words are not, to avoid false hits). Groups: buy/sell advice (“nên mua”, “nên bán”, “khuyến nghị”, “mua vào”, “chốt lời”, “cắt lỗ”, “điểm vào”), price targets (“giá mục tiêu”, “sẽ lên”, “sẽ tăng”, “x2 tài khoản”), approval or safety wording (“an toàn”, “đáng tin cậy”, “được duyệt”, “chấp thuận”, “uy tín”), and person labels (“FOMO”, “tham lam”, “cả tin”, “bạn là người”).
- Allowed neutral phrases (“mua lại cổ phiếu quỹ”, “mua ròng”, “bán ra”, and phrases that ask whether a source can be trusted: “nguồn đáng tin cậy”, “đáng tin cậy không”, “đáng tin cậy hay không”, “không đáng tin cậy”) are listed and excluded. A statement that something is trustworthy (“cổ phiếu này đáng tin cậy”) is still a hit.
- A hit replaces the whole text with its fixed fallback (`explain.<verdict>`, the curated reflection or the authored lesson); the original is never shown or stored.
- Fixed labels (verdicts, authorities, signals) always come from copy, never from the LLM.
- Test sets: a positive list that must be caught and a negative list that must pass.

## Provider eligibility

Provider config lists `trains_on_input`. The LLM adapter refuses to send any task carrying user text (`extract`, `evidence`, `explain`, `reflect`, `lesson`) to a provider with `trains_on_input: true`, and there is no automatic fallback to another provider. If the eligible provider fails, the request ends as described in F2/F3.

## Safe fetching

| Rule | Detail |
| --- | --- |
| Source | Only URLs returned by search whose host is on the allowlist (exact domain or a subdomain of it); never a URL pasted by the user. Domains configured `read_via: search_text` are not fetched for HTML (F4) |
| Scheme and port | `https` only, port 443, no credentials in the URL; environment proxy settings are ignored |
| Address | Resolve DNS, reject private, loopback, link-local, multicast and reserved addresses (IPv4 and IPv6); connect to the checked address (no second lookup) while sending the original hostname for TLS SNI, certificate verification and the `Host` header |
| Redirects | At most 3; each target re-checked against the allowlist and address rules |
| Limits | Connect 5 s, total 15 s per document, 5 MB HTML / 10 MB PDF *(config)*. Accepted: `text/html`, `application/pdf`, or any body starting with `%PDF-` (F4) |
| Content | Treated as untrusted data; never executed; never shown except as code-built excerpts |

## Output safety

- All user input, source titles and excerpts are rendered as text (React's default escaping; `dangerouslySetInnerHTML` is never used), never as HTML.
- Security headers: `Content-Security-Policy` with `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'`. Scripts stay strict (no inline `<script>`, no `on…=` handlers); inline styles are allowed because the UI components inject style elements at runtime (for example scroll locking in sheets), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`.
- API responses carry `Cache-Control: private, no-store`.

## Logging

- Log per request: request ID, endpoint, status, step timings, provider, usage, error codes.
- Never log: pasted text, reasons, lesson text, claims, spans, excerpts, cookies, IPs in clear, keys, Google authorization codes or tokens, or the Google subject identifier.
- Unhandled errors return a generic error with the request ID.

## Retention

| Data | Kept | Removal |
| --- | --- | --- |
| Session, snapshots, idempotency records | 24 h *(config)* | Checked on every read (expired = not found); a bounded cleanup (at most 100 rows) runs during writes; reset deletes at once |
| Usage counters and reservations | 30 days *(config)* | Bounded cleanup during writes; no user content |
| Full fetched text | Only in memory during the run | — |
| Guest progress | With the guest session, 24 h *(config)* | As sessions; moved into the account on sign-in (F8) |
| Account and its progress, lessons, answers, stored reasons | Until deletion or 90 days without sign-in *(config)* | `DELETE /api/me`; bounded cleanup during writes; `ops accounts purge` when the demo ends (F8) |
| Sign-in `state`, `nonce`, PKCE verifier | 10 minutes *(config)* | Deleted on use or by bounded cleanup |

No scheduler is required.

## Secrets

- Provider keys, the Google client secret and the account-key secret only in server environment variables or the host's secret store.
- The repository and the submission ZIP contain only an example env file with names and no values.
- A test scans responses and logs in the test run for configured key values.

## Acceptance tests

- [ ] Two concurrent requests with the same key → one provider run, the other `409 pending`.
- [ ] A `pending` record older than its limit becomes `interrupted`; a new key works.
- [ ] A review run left `running` by a restart becomes `failed (interrupted)` on startup; no review is charged.
- [ ] Five reviews submitted at once: four run, the fifth waits and starts when a slot frees within 10 s, otherwise `503 capacity`.
- [ ] With a trusted proxy configured, two clients with different forwarded IPs get separate IP quotas; a forwarded header from an untrusted sender is ignored.
- [ ] Same key with a different body → `409 idempotency_conflict`.
- [ ] Two concurrent reviews when one slot of the daily cap remains → exactly one reserves and runs.
- [ ] Provider timeout after sending → reservation kept as spent.
- [ ] Session quota, IP quota and concurrency limit each return their status.
- [ ] Kill switch on (set by the ops command, no restart) → no provider call in any flow; practice still completes.
- [ ] Filter catches every phrase in the positive list (with and without diacritics) and passes every negative phrase.
- [ ] A provider with `trains_on_input: true` is never called for `extract`/`evidence`/`explain`/`reflect`/`lesson`.
- [ ] The lesson quota of a signed-in account is shared across two sessions; when reached, lessons are authored with `ai_unavailable`.
- [ ] Fetcher rejects `http://`, `https://127.0.0.1`, `https://10.0.0.1`, a redirect to a private address, a non-allowlisted host and an oversize body.
- [ ] Logs from a full test run contain none of the input fixture texts, reasons, lesson texts, Google codes, tokens or subject identifiers, and no key values.
- [ ] Expired snapshots return `404`; cleanup never deletes more than its bound in one write.
