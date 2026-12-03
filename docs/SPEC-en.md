# refina — Submission MVP Specification

**Status: Accepted scope for implementation; not a statement of implemented functionality.** This is the canonical product contract. SPEC-vi.md is its Vietnamese counterpart.

## 1. Product and user value

refina helps Vietnamese-speaking adult beginners learn to make investment decisions with virtual money and examine the public evidence behind investment information. Primary contest topic: AI Assistant; supporting capability: Anti-Fraud.

The initial audience is a beginner who already has a concrete question or intention to explore investing. A standalone app cannot assume that people confident in an exclusive tip will seek verification. Overconfidence and attraction to exclusivity are product hypotheses, not diagnoses or measured facts about victims. Do not claim that the app intercepts external chats, prevents real losses, or proves readiness to invest.

There are two equally visible, independently useful home actions:

- **“Thử trước khi đầu tư”**: a short learning path. About ten authored fictional lessons for beginners, in three stages that move from reading information to placing a complete order on invented companies, then a reviewed library of real past events of listed companies with cited sources and official historical prices, where the user practises placing a realistic order. In each scenario the user decides with virtual money, sees the consequences, can get an AI reflection on the reason, then reads a lesson the AI writes for that choice and reason from authored notes, and answers a short quiz that code grades. Per-topic mastery decides what is suggested next and how much of a real order the user handles; code notices recent decision habits from the user's own choices; after the authored lessons the AI writes new fictional practice scenarios for the topics still being learned.
- **“Kiểm tra thông tin”**: paste text and see supported claims, unknowns, forecasts and evidence. No lesson or practice prerequisite.

The flows serve one progression without depending on each other. The first teaches a beginner how investment information and decisions work. The second is a research tool for someone who has learned the basics but lacks the confidence or experience to find evidence for a message; a lesson links to it with “Tự kiểm tra một tin thật”, and a report links back to practice.

Use starts as a guest with no personal data. Signing in with Google is optional and only keeps learning progress across visits and devices. This is a contest demo: it collects no real personal data beyond the Google account identifier, tells the user what is stored, lets them export and delete it, and deletes the account store when the demo ends.

Success for practice means recognising an assumption or consequence, answering the topic's quiz questions correctly after the lesson and applying the idea in a later scenario. Success for checking means saving evidence-review effort and understanding what has and has not been established. Profit, confidence, trade count and daily engagement are not success metrics.

## 2. Scope boundary

| Required | Excluded from this release |
| --- | --- |
| One desktop-first home page (actions, introduction, usage guide, how the check works, help) and two independent flows; guest use without sign-in; optional Google sign-in for progress | Email/password or email-link accounts, roles, profiles, social features, any sign-in before an activity |
| About ten authored fictional lessons in three stages, some of them fictional events with an invented price series and the same order screens as real events; a beginner glossary and an optional, reopenable walkthrough; optional free-text reason and AI reflection; AI-written fictional practice scenarios for topics still being learned, checked by code | Full broker simulator (beyond the simplified real-event order of F10), positions across events, live or intraday prices, portfolio tracking |
| Reviewed library of real past events with cited sources, the exchanges' official daily session prices and a simplified order simulation | Runtime search for new events, AI-written facts about real companies, price predictions, real orders |
| AI lesson per scenario from authored topic notes; quiz from an authored question bank graded by code; per-topic mastery, order level, decision habits and next suggestion chosen by code | LLM-graded answers, placement or level test, scores presented as readiness, labels of the person, long curriculum, AI-written scenarios about real companies |
| Text input; live bounded search; reading allowlisted sources as HTML or text PDF | URL-only input, image upload, arbitrary URL fetching, browser automation, OCR of scanned PDFs and PDFs from non-allowlisted sources |
| Exact excerpts, relevant primary evidence and explicit unknown/incomplete states | Ticker profiles, broad company research and private-information access |
| One LLM provider eligible for user text and one search provider | Multi-provider failover, agents with arbitrary tools |
| Session-isolated reviews; guest and account progress with export and deletion; cost limits and error recovery | Storing pasted check text, sharing or selling user data, alerts and monitoring |
| Working public deployment, focused evaluation and complete submission assets | Return predictions, buy/sell advice, readiness scores or fraud verdicts about people |

## 3. Screens and interaction

### 3.1 Home

Show the two actions above, a short purpose statement and “Trải nghiệm học tập bằng tiền ảo; không có giao dịch thật.” No mandatory onboarding, assessment or sign-in; the beginner walkthrough and glossary (§3.2) are optional help. A user can reach a useful activity without entering personal information. The app bar offers “Đăng nhập bằng Google” as an option to keep progress; it never blocks an action. Below the actions, home introduces the problem, the solution and the goal, gives a step-by-step guide to both flows, explains how the check works and ends with a help section of questions and answers; the app bar links to the guide and to help. None of it is required before an action, and it states no statistic without a cited source. The disclaimer (§7) appears on home and at the bottom of practice and report screens. Layouts are designed desktop-first and still work from 360 px wide on current mobile Chrome and Safari.

### 3.2 Learning path and practice

**Path.** The practice action opens a learning path: about ten authored fictional lessons in a fixed order, each with one main topic, grouped in three stages (reading information; prices and orders; a complete round). A lesson is either a scenario or a fictional event: an invented company, ticker and price series, labelled fictional, practised on the same screens and with the same order rules as a real event. Each lesson adds one thing the real events use, so a user reaches them having practised every screen part and term. Then a library of real past events, then new fictional practice written for the user (below). Nothing is locked. Code marks one suggested item: the first unfinished lesson, then real events covering the topics the user is still learning and their recent habits, basic events first while the order form is still simple, then generated practice for a topic still being learned (F9). Progress shows done or not done, a mastery label per topic, the current order level and any recent decision habit, described as the user's own choices (“Trong 5 lần gần đây, bạn mua 2 lần ngay sau phiên giá tăng mạnh.”), never as a label of the person.

**Beginner help.** Every market term the app shows (such as share, ticker, session, reference, ceiling, floor, open, close, lot, tick, LO, ATO, ATC, T+2, fee, tax, primary source, press, price chart, market index) can be opened for a short fixed explanation, wherever it appears in lesson, practice, event and check screens; a glossary lists them all. A guided tour first shows the parts of the learning path screen, then walks the user through one real event while they practise it: sources, price chart, decision, the order and its process from decision to result, fees and tax, reflection, lesson and quiz, explaining each concept on the way. It is offered to a visitor with no finished lesson, never blocks an action, can be closed at any step, and can be reopened at any time, at the step the user is on. All of this is authored copy that explains how things work; it never says what to buy, sell or choose (F1).

**A fictional scenario:**

1. Open a labelled, authored fictional scenario without requiring a ticker or pasted text.
2. Select a virtual practice budget; default 2,000,000 VND, configurable. Presets: 500,000, 2,000,000, 5,000,000; custom whole VND within configured bounds (default 100,000 to 100,000,000).
3. Choose one: **wait** (“Chờ thêm thông tin”), **decline** (“Không tham gia”) or **allocate**. Allocation presets: 25% or 100% of the virtual budget; custom whole VND from 1 to the budget. Wait and decline mean zero allocation. No real order is created.
4. Show favourable and adverse hypothetical outcomes immediately. Each scenario defines its own hypothetical returns; defaults +10% and -20%, applied to the allocated amount only. Neither outcome has an implied probability or is a prediction. Unallocated virtual money is held unchanged for the exercise.
5. Offer “Điều gì khiến bạn chọn vậy?” with authored reasons and an optional custom reason, maximum 1,000 characters. Selecting a preset is sufficient; do not require a typed answer or confidence score. The first useful consequence is visible before this step.
6. A selected preset reason of an authored scenario or event is answered with the reflection authored for that reason, after a fixed sentence about the choice, without AI. Ask for AI-processing consent once per page session, immediately before the first AI request. With consent, return for a written reason (or a reason of a generated scenario) one short reflection and one question tied to a span of that reason; the LLM returns that span and code accepts it only if it is an exact substring of the reason. Otherwise, and without consent, show the authored reflection for that scenario and choice. No invented motives, labels such as “you are FOMO”, buy/sell advice or approval. No search about the fictional company.
7. Open the lesson and quiz (below), change the allocation, return to the path or go home.

**A fictional event** follows the real-event steps below on invented data: its context cites invented sources marked primary or press, with no links; its price series is authored and obeys the same session rules; every screen carries the fictional label (§7) in place of the real-event label. Each fictional event opens with the order form its lesson teaches (watch only, simple, limit or full), which the user can raise (F10).

**A real event** follows the same steps with these differences (F10). The screen names the real company, ticker and exchange, and shows only what was public on or before the decision date, each sentence with its cited source and exact excerpt, and the daily closing prices up to that date. The decision is a realistic order with virtual money for the next session: buy (a number of shares in whole lots, a limit price inside that session's price band and on the tick, or an at-the-open order), wait or decline. The order fills or not according to that session's real open, high and low prices; after a fill the user chooses when to sell, no earlier than settlement allows, with a closing-price or limit order. The result shows the fills, illustrative broker fees and the sale tax, the cash at the end and the profit or loss, the full price chart, the market index over the same sessions when available, and what happened next with sources, labelled as past and not a forecast and as a simplified simulation. Event text and prices are prepared and reviewed before release; nothing about a real company is generated or searched at runtime.

**The order grows with the learner** (F10). A beginner first sets only an amount: the app buys the whole lots it covers at the opening price and sells at the close of the last session, and says so. Once the quiz shows the user understands lots, ticks and the price band, the form adds the share count and the limit price; once fees, tax and settlement are understood, it adds the sell session and sell order. The user can open the fuller form at any time. The first time a concept appears, a short card explains it with one check question that does not count toward mastery, and each order term has a short explanation on hover or tap.

**Lesson and quiz.** After the consequences the user can open a lesson. With AI consent, the AI writes a short lesson from the topic's authored key points, the scenario, the user's choice and, if given, the reason; every section cites the key points it uses and code rejects anything else, labelled “Nội dung do AI viết từ ghi chú bài học có sẵn.” Without consent or on any failure the authored lesson is shown. Under it, three questions from the authored bank; code grades them, shows the authored explanation and updates the topic's mastery (new, learning, understood). No total score, grade or readiness. The lesson offers “Tự kiểm tra một tin thật”, which opens the text check.

**More practice** (F9, F10). After the authored lessons, “practise another real event” opens a reviewed real event the user has not completed, chosen by code from the user’s order level, recent habit and topics still being learned; the level is a preference, not a lock. When every event is done, the authored review of a topic still being learned is suggested. The library is grown before release: a development tool researches candidates with AI help, filters them automatically and keeps them as drafts, steered by aggregate counts of what learners are running short of; a draft reaches the app only after the owner reads it and approves it. Nothing about a real company is generated or searched while a user waits. Runtime generation of fictional scenarios is retired (F11); scenarios saved earlier stay available.

Math is deterministic: allocated outcome = allocation × (1 + return); total outcome = budget + allocation × return. For a real event the order simulation of F10 applies instead: fills from the session prices, fees and tax per order, each rounded half up. All amounts are whole VND; compute in exact decimal arithmetic and round half up to whole VND only for display and responses. The browser computes outcomes for immediate display; `POST /api/practice` recomputes them and the server result is authoritative. Budget must be positive; allocation must be nonnegative and no greater than budget; an event order must use whole lots, a valid price and no more than the cash. Wait/decline uses zero allocation and explicitly describes no simulated exposure.

Scenario A: a fictional group claims an undisclosed corporate event, privileged access and a certain return. Scenario B: a different fictional situation has an attributed event but an unsupported price forecast; include new context rather than repeating the same answer. The later fictional lessons, scenarios or fictional events, each add one new topic. Authored evidence is labelled fictional and is never presented as retrieved news. A source being present does not establish a return.

If AI is unavailable, calculations, curated reflections and authored lessons remain usable, marked “Phản hồi từ tình huống có sẵn; AI tạm thời không khả dụng.” Without consent the curated reflection is marked “Phản hồi từ tình huống có sẵn.” Do not call either a live AI request.

### 3.3 Text check

1. Accept 20–3,000 characters after trimming; reject oversize input, never truncate silently. A URL alone gets “Hãy dán nội dung tin cần kiểm tra; bản này chưa đọc link trực tiếp.” Vietnamese is the supported input language; text in another language gets an out-of-scope message. Show supported scope before submission.
2. Ask for concise AI-processing consent immediately before the first external request, not before local practice. Do not send any user text without it.
3. Show honest progress: analysing text, searching public sources, reading evidence, preparing result. Submitting starts a bounded run on the server and returns at once; the page polls the run and shows only the stage the server reports. Simulated timers are prohibited. The run continues if the page is closed, locked or loses connection, and polling resumes when the user returns. Prevent duplicate submissions; one running review per session.
4. Present a plain summary, per-claim results, forecasts/opinions, persuasion spans, checked-at time and coverage. Evidence expands below each claim. If the text has no checkable Fact, the report says so and still shows opinions, forecasts and signals. Reading the result never requires a reflection answer.
5. Offer inspect sources, recheck (a fresh run; also the way to retry an incomplete check), optionally try a practice scenario, or finish. No automatic future monitoring.

## 4. Evidence and uncertainty contract

### 4.1 Extraction and limits

LLM extracts atomic claims with exact input spans, type (Fact/Opinion/Forecast), entity, event time and qualifiers. Preserve “planned”, “approved”, “completed” and alleged status. A claim about an existing approval is a Fact even if completion is future. A price increase remains a Forecast even if the event is verified.

Extract at most 8 claims (config); a longer list is cut with a visible note. Verify at most two Facts per request, chosen by code: Facts the extraction marks as central to what the message asks the reader to do first, then order of appearance. Additional claims remain visible as “Chưa kiểm tra: đã đạt giới hạn”, excluded from any whole-input conclusion. Default: one targeted query per checked Fact, five search results per query, three fetched documents (HTML page or text PDF) in total and 90 seconds end-to-end. Limits and source domains live in config. A successful broad statement must never be inferred from checking only a narrow part.

Search receives only necessary entity/event keywords, not raw private messages, account details or full user reasons. LLM requests containing user text or derived claims use a configured provider with `trains_on_input: false` only. If none works, return AI unavailable; do not silently switch to a training-enabled pool.

### 4.2 Evidence eligibility

The MVP counts direct primary records from an explicit supported-source allowlist as decisive evidence. Each allowlist entry declares its domain and authority scope (regulator, exchange, securities depository or a named issuer); a source counts only for entities inside its scope, and an issuer website counts only when its entity–domain mapping is in config. Press sources may provide context, but do not alone produce Confirmed/Refuted in this release. Display this scope at input and result.

The source must have authority for the exact entity, event, time and proposition. An issuer disclosure does not verify its future stock return, a forwarded sender's identity or their privileged access. An old similar event, missing announcement or failed search is not counter-evidence. If event time cannot be established for a time-sensitive claim, do not count the evidence as decisive.

Fetch source content and number sentences. LLM returns sentence IDs and Supports/Refutes/Unrelated. Code validates IDs, builds short verbatim excerpts and computes verdicts. Search snippets, generated prose and unread pages never count as fetched evidence. For an allowlisted domain whose pages cannot be read without JavaScript, the full page text that the search provider returns for that exact result URL may stand in for a direct fetch, when configured for that domain; it is read and validated like a fetched page. Domains readable neither way are not supported and are listed as such. Multiple pages quoting one origin do not create independent support. Evidence that is superseded remains context with an explicit explanation; do not silently choose a convenient time version.

Store only short excerpts, public URLs, source identity, publication/event date where known and retrieval time. Full fetched text exists only during processing. Unknown dates must be labelled. Report significant contradictory context, including relevant reporting against a primary denial, without counting unverified reporting as proof.

### 4.3 Verdict order for each checked Fact

Apply to eligible, same-scope primary evidence after resolving explicitly superseded versions:

| Order | Condition | Verdict / Vietnamese label |
| --- | --- | --- |
| 1 | Both direct support and direct counter-evidence | Conflicting / Các nguồn mâu thuẫn |
| 2 | Direct counter-evidence only | Refuted / Bị bác bỏ |
| 3 | Direct support only | Confirmed / Đã xác nhận |
| 4 | Otherwise | Not enough evidence / Chưa đủ bằng chứng |

Direct support counts only when every number and date in the Fact appears in the quoted excerpt of that source; code checks this, and otherwise the source is shown as context.

Opinion/Forecast has no truth verdict. An unavailable/timeout page is not evidence of any stance. Verdicts refer to the individual proposition, never to the whole message or the safety of acting.

### 4.4 Coverage is separate from verdict

Every report includes `coverage`: complete, partial or unavailable; and explicit limitations (source not readable, timeout, cap reached, no relevant result, out of scope). Complete means the bounded configured procedure finished, not that the entire web was searched.

Status is `done` when coverage is complete and `incomplete` otherwise. If tools fail, the overall status is incomplete even when a completed claim has a supported verdict. Do not say no evidence exists when the search did not finish. Submitting the same normalized text again in the same session returns the existing snapshot with the cache label and its original checked-at time; only an explicit recheck runs again. Rechecks create new snapshots and preserve earlier as-of results until reset/expiry.

### 4.5 Purported leaks and persuasion

Separate the alleged event, claimed exclusive access, future return and request to act. Lack of a public announcement never disproves the event. Show: “Chưa có đủ bằng chứng công khai để xác nhận hoặc bác bỏ thông tin này tại thời điểm kiểm tra.”

Signal types are fixed: exclusivity, secrecy, urgency, guarantee, claimed authority and payment request. Show a signal only when grounded in an exact input span and context; the LLM proposes span and type, and code keeps it only if the span is an exact substring of the input and the type is in the list. Neutral reporting or a quotation rejecting a promise must not be treated as endorsing it. Signals do not decide the truth verdict and do not prove a person is fraudulent. No combined fraud score is required.

Offer an optional question about consequences if the claim is wrong. Do not demand confidential documents, source identities or access to private groups. Later confirmation of an event does not authenticate the original sender, prove advance knowledge or validate promised returns.

## 5. Minimal API and data contract

| Endpoint | Contract |
| --- | --- |
| GET /healthz | Local service/storage health only; no external calls or credit usage |
| GET /api/scenarios | The fictional lessons, choices, hypothetical assumptions, presets and client config; no secrets |
| GET /api/events, GET /api/events/{id} | The list holds reviewed real events; the item also serves a fictional event of the path. Context, sources, session prices, trading rules, fees, outcome |
| GET /api/path | Optional ai_consent query for the suggestion; path items with progress, topic mastery, order level, active habits and the suggested item for this guest session or account |
| GET /api/generated-scenarios/{id} | A fictional scenario saved earlier, owned by this guest session or account; creating new ones (POST) is disabled and answers unavailable |
| POST /api/practice | scenario_id (fictional, generated or event), choice, virtual_budget_vnd, allocation_vnd (fictional) or order (event: shares, buy order, optional sell order), reason, ai_consent; requires Idempotency-Key; server validates math and returns consequences, reflection and `reflection_mode: ai/curated/none` (`none` when no reason was given) |
| POST /api/lessons | The practice fields plus ai_consent; requires Idempotency-Key; returns the lesson, `lesson_mode: ai/authored` and quiz questions without answers; records the scenario as done |
| GET /api/lessons, GET /api/lessons/{id} | Saved lessons of this guest session or account only |
| POST /api/quiz-answers | lesson_id and answers; requires Idempotency-Key; returns correctness, authored explanations and updated mastery |
| GET /api/auth/google/start, GET /api/auth/google/callback, POST /api/auth/sign-out | Optional Google sign-in (OpenID Connect, PKCE, `openid` scope only) and sign-out |
| GET /api/me, PUT /api/me/settings, GET /api/me/export, DELETE /api/me | Sign-in state, reason-storage consent, export of all stored account data, account deletion |
| POST /api/reviews | text, ai_consent; requires Idempotency-Key; starts a bounded run and returns its report ID at once (202), or an explicit validation/quota/busy error |
| GET /api/reviews/{id} | Session-owned only, inaccessible to other sessions: the current stage while running, then the saved snapshot or a structured failure |
| POST /api/reviews/{id}/recheck | Original text, ai_consent and Idempotency-Key; starts a fresh bounded run with the same budget requirements; new ID linked to prior snapshot |
| DELETE /api/session | Delete that session's private snapshots and guest progress and reset local practice data |

Use a random server-issued session in an HttpOnly, Secure, SameSite cookie. A guest session has no identity. Signing in links a new session to an account identified only by a keyed hash of the Google subject identifier; no email, name, picture or Google token is stored.

Progress (completed scenarios, choices, lessons, quiz answers, mastery) is kept for a guest session for its lifetime and for an account until deletion or a configured period without sign-in; the whole account store is deleted when the demo ends. Reasons are stored only for a signed-in user who turned on a separate reason-storage consent, and are deleted when it is turned off. Before sign-in the user sees what is stored, why, for how long and how to delete it. Pasted check text is never stored. State-changing endpoints validate origin. POST responses are private/no-store. Read endpoints must not expose another session's report even if its ID is known. Reset clears corresponding browser state as well.

All POST endpoints that can call AI or change progress require a key scoped to session and endpoint. The same key/payload never repeats provider work; a different payload with that key returns 409. A pending duplicate returns a structured pending/409 response, not a second run. Failed-request replay does not silently spend again; an explicit user retry uses a new key within budget.

Keep pasted text only in browser memory while the page is open. Store its normalized SHA-256 digest in the private snapshot, not the original pasted message. Recheck resubmits the original text and fresh consent acknowledgement; the server matches its digest to the owned prior snapshot. If the text was lost on reload, ask the user to paste it again; changed text starts a new review instead of silently reconstructing it from extracted claims. Reset clears in-memory text. Reports may contain the short input spans needed to explain claims/signals under the same retention policy.

Report fields: id, prior_id (nullable), checked_at, status (done/incomplete), coverage, source_mode (live/cache/sample/curated), summary, checked_sources, limitations, claims, persuasion_signals, consequence_question flag. A claim has id, text, original_span, type, checked flag, verdict (nullable), explanation (nullable), a fixed-copy explanation key used when there is no generated explanation, a purported-leak note key (nullable), evidence. Evidence includes URL, title, source authority, publication/event date or unknown, retrieved_at, stance, sentence IDs and exact excerpt. Each signal includes type, exact input span and the copy key of its fixed explanation. Fixed text is sent as copy keys, never as server-written prose. The summary is composed by code from fixed copy and counts; it never gives a whole-message verdict. A claim explanation is generated after the verdict, with the verdict as input, and passes the recommendation filter; otherwise the fixed explanation for that verdict is used. `source_mode`: `live` fresh run, `cache` same-session snapshot reused, `sample` pinned sample snapshot, `curated` curated-corpus fallback. Provider outages may return a structured busy response without a report. UI must distinguish it from a completed unknown verdict.

Any curated-corpus fallback must say the document count, capture date and scope at input and result. Outside-corpus claims are outside scope, not disproved. Pinned samples carry fictional/live-snapshot labels and original timestamps. They never pass as fresh requests.

## 6. Architecture and operations

Python 3.12, FastAPI and one uvicorn worker serve the API plus the static frontend build on one HTTPS origin. SQLite on a verified persistent volume stores session-private snapshots, idempotency records, shared budget counters, guest and account progress. No Postgres, scheduler, task queue or separate frontend hosting is required. The deployment host is selected only after access, cost eligibility, HTTPS, environment secrets and persistence are verified. Review runs are owned by the server, not by the HTTP request, so proxy timeouts and client disconnects cannot cut them short or bypass budget settlement or idempotency; a run interrupted by a restart ends as a structured failure. Test a run near the deadline, not just health.

Use one eligible LLM provider and one search provider behind small backend adapters; keep prompts versioned and structured outputs validated. Verify provider/model identifiers with a real call before relying on them. No sampling parameters are necessary. Keep UI copy centralized in one Vietnamese copy file. No MoMo branding.

All provider keys remain on the server. Before an external call, reserve configured worst-case usage atomically in SQLite; settle actual usage afterwards and conservatively retain reservations where outcome is uncertain. Enforce global and per-session call caps, limited concurrency and IP limits for anonymous abuse. Defaults (config): per session 10 reviews and 20 AI reflections per 24 hours; per IP 60 reviews per 24 hours (people on one office or event network share an IP); at most 4 reviews running at once, a new review waiting up to 10 seconds for a slot; 150 search calls per day; a global daily spend cap per provider. A server-side kill switch disables AI and search without a redeploy: practice falls back to curated reflection and text check returns busy. AI lessons have their own per-session or per-account quota (default 20 per 24 hours) and fall back to the authored lesson. Generated scenarios have their own per-session or per-account quota (default 10 per 24 hours); when it is reached the authored review is offered. No new paid service, payment method or non-credit spending without the owner's authorization. A public anonymous trial is not a reason to remove budget controls.

Google sign-in runs entirely on the server: authorization code with PKCE, `state` and `nonce`, ID token signature, issuer, audience and expiry verified; the client secret stays in the server environment. Sign-in attempts are rate-limited per IP. Historical prices for real events are fetched once by a development tool and stored with the event content; the running app calls no price provider.

Fetch only allowlisted HTTPS sources from search results. Validate public IP destinations and every redirect, disallow credentials/nonstandard ports, enforce DNS/address checks, response size and time limits; block private/link-local/loopback targets. Text PDFs from allowlisted sources are read within page and size limits (default 20 pages, 10 MB); a PDF without a text layer is recorded as unreadable, not as evidence. Do not fetch pasted arbitrary URLs. Treat source text as untrusted data, never tool instructions; escape all displayed content. Never display unvalidated LLM HTML.

No background monitor. Keep local curated practice usable during AI/search outages. Logs contain timing, request IDs and usage, not raw user text or keys. Session-private data and the guest session cookie have configurable expiry, default 24 hours, and user reset; a signed-in session lasts 30 days by default and account data follows §5; enforce expiry on reads/writes, without requiring a scheduler. Do not share user-derived claims or raw input through global caches. Public source metadata may be reused separately. Times are shown in Vietnam time (GMT+7).

## 7. Mandatory Vietnamese copy

- Scope: “Bản này kiểm tra tối đa 2 dữ kiện, ưu tiên các nguồn công khai được hỗ trợ. Báo chí chỉ được dùng làm ngữ cảnh.”
- Uncertainty: “Chưa đủ bằng chứng không có nghĩa là tin sai, và cũng không có nghĩa là tin đáng tin.”
- Incomplete: “Việc kiểm tra chưa hoàn tất. Một số nguồn chưa được truy cập; đây không phải kết luận rằng thông tin không tồn tại.”
- Simulation: “Đây là kịch bản giả định, không phải dự báo hoặc xác suất thị trường.”
- Disclaimer: “refina hỗ trợ học và kiểm tra thông tin, không đưa ra khuyến nghị mua hay bán. Mọi số tiền trong bài thực hành là tiền ảo.”
- Consent: name the actual configured processors and external processing locations when known; explain that pasted text/reasons go to the eligible AI provider and selected keywords go to search. Never promise unverified provider terms.
- Historical outcome: “Đây là diễn biến giá đã xảy ra của sự kiện này, không phải dự báo cho tương lai.”
- Simulated order: “Khớp lệnh mô phỏng đơn giản theo giá thật của phiên, chưa tính khối lượng và thứ tự lệnh. Phí môi giới là mức minh hoạ.”
- Simulated order, fictional event: “Khớp lệnh mô phỏng đơn giản theo giá hư cấu của phiên, chưa tính khối lượng và thứ tự lệnh. Phí môi giới là mức minh hoạ.”
- Real event: “Sự kiện có thật, tóm tắt từ các nguồn được dẫn. Đây không phải đánh giá hay khuyến nghị về doanh nghiệp.”
- Fictional event: “Sự kiện hư cấu để luyện tập. Công ty, mã cổ phiếu, nguồn và giá đều không có thật.”
- AI lesson: “Nội dung do AI viết từ ghi chú bài học có sẵn.”
- Generated scenario: “Tình huống hư cấu do AI viết cho chủ đề bạn đang học. Mọi tên người và doanh nghiệp đều được đặt ra.”
- Habit: “Đây là mô tả các lựa chọn gần đây của bạn, không phải nhận xét về bạn.”
- Mastery: “Mức nắm bài chỉ phản ánh câu trả lời của bạn trong refina, không cho biết bạn đã sẵn sàng đầu tư.”
- Sign-in notice: what is stored, why, for how long, that reasons are stored only if turned on, how to export and delete, and that the demo's account data is deleted when the demo ends.

Never use approval/safety labels, buy/sell recommendations or price targets. Fixed labels come from copy, not LLM output. Apply a recommendation filter to all generated explanations; if invalid, use a neutral fixed fallback rather than showing the original text. Confirmation colour must not make an entire message look safe.

## 8. Release acceptance

| Area | Required pass |
| --- | --- |
| First use | Anonymous visitor on a phone reaches both flows without onboarding, login or a ticker |
| Path | Suggested item follows progress, mastery and habits; order level follows mastery and can be raised by the user; nothing is locked; a guest can finish lessons without signing in |
| More practice | Only reviewed events the user has not completed are offered, in the F9 order; unreviewed drafts never load in production; runtime generation answers unavailable without a model call |
| Practice | Useful consequence appears before optional reasons; presets suffice; invalid amounts fail; favourable/adverse/zero exposure are correct; changing the reason produces a grounded reflection or a labelled fallback |
| Lesson and quiz | A lesson is a validated AI lesson or a labelled authored one; it cites only authored key points and names no other company; quiz grading and mastery follow the authored answers; no score or readiness wording |
| Real event | Before the choice only pre-decision information and prices are shown; every sentence has a source with an exact excerpt; orders follow the lot, band, tick, settlement and cash rules; fills, fees, tax and the result follow the stored official session prices; the historical and simulation labels are shown |
| Beginner path | Ten fictional lessons in three stages; fictional events are labelled on every screen and use only invented companies, tickers and sources; every listed term can be explained where it appears; the walkthrough never blocks an action and can be reopened |
| Account | Google sign-in merges guest progress; no email, name or token is stored; reasons only with storage consent; export and deletion work |
| Live check | At least one new phrasing outside pinned samples completes on the public deployment using actual AI, search and fetched evidence |
| Evidence | Excerpts match fetched sentences; bad IDs are rejected; wrong event/date and copied-origin examples do not produce false support |
| Unknown | Missing disclosure and exclusive-access framing alone do not refute/confirm; forecasts never inherit event confirmation |
| Failure | Timeout/search failure gives incomplete/unavailable, not a fabricated completed search; no training-enabled fallback for user text |
| Boundaries | Two-Fact cap and source scope are visible; press-only support remains insufficient in this MVP; user can finish without practising |
| Security/cost | Session isolation/reset/expiry, duplicate submission, concurrent quota reservation, kill switch, unsafe fetch targets and secret exposure checks pass |
| Delivery | Public HTTPS works from a fresh session outside the developer's machine; README setup and submitted assets are verified |

Tests use mocked providers and fixed documents. A separate opt-in live smoke test uses approved credits. Prepare a held-out evaluation before tuning: content cases (two supported, two refuted, two unresolved including a purported leak, and one conflicting when a real primary-source conflict can be found; if none is found, say so in the evaluation report and cover the conflicting rule with fixed-document tests, never with an invented case), plus a separately reported injected retrieval failure. Record as-of labels and source basis. Also test forecast separation and duplicate-origin behaviour. Report counts, false confident conclusions, excerpt match counts and latency; do not extrapolate population accuracy.

If real testers are available, report unassisted completion and quiz answers after lessons with actual sample size and observed difficulties. Otherwise state that user validation remains unperformed. Never fabricate impact metrics.

## 9. Feasibility gate

The implementation agent must inspect the repository and available environment before asking the owner technical questions. Configured credentials are references, not proof of access. Record non-secret findings in ARCHITECTURE.md.

1. Which eligible LLM can successfully process Vietnamese text from the deployed runtime, with confirmed terms, credit coverage, current model ID and a hard budget? Test a synthetic public input. Do not request or print secrets in chat.
2. Does the configured search provider work within an authorized quota, and can the deployed runtime find and read a real allowlisted primary source (HTML or text PDF) and build an exact excerpt? Search snippets alone do not pass. If the main primary sources publish only scanned PDFs or script-rendered pages, report it: that decides whether the live-check criterion is reachable within §2.
3. Is there an already authorized host with HTTPS, secret storage, a persistent volume and confirmed no-unapproved-charge operation? Check existing project resources first. If none exists, surface this as a real deployment blocker; do not assume the product owner knows an infrastructure answer.

4. Does a Google OAuth client, created by the owner, accept the deployed origin's redirect URI with the `openid` scope only, for any Google account without a verification review? If not, sign-in stays hidden and every flow works as a guest.
5. Can the event tool read the official daily session prices for the chosen events from the exchanges' own statistics pages, and what are the data rights of those prices for this demo? Record the answer; if the right to show prices is not confirmed, the owner decides whether events show prices or only cited outcome text.

If these fail, continue local practice/UI and mocked integration independently while resolving access. A curated corpus is an explicitly labelled reduced-scope rescue option, not a substitute for passing the live-check acceptance criterion. Do not describe the online-AI submission as ready until that criterion passes or the owner explicitly accepts a narrower product claim. Timing and work assignment do not belong in this specification.

## 10. Submission and source hierarchy

Deliver a working public product; a one-A4-page PDF guide with URL and access instructions; source ZIP with runnable README, dependencies, AI development/runtime tools, pre-existing assets and data-rights declarations (including the historical price source and cited event sources); up to ten PDF slides; and an MP4 under three minutes showing actual running behaviour. Distinguish fictional samples, cached results and fresh calls. Follow official submission/freeze rules; do not invent permission to update a submitted app after the deadline.

Sources: [official brief](https://techday.momo.vn/topic.html), [official rules](https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf). Official criteria are creativity, quality/completion and impact potential; no official weights are asserted here.

Document authority: SPEC-en.md > docs/features/* for feature detail > ARCHITECTURE.md for implementation structure > CHECKLIST.md for work ordering. README and AGENTS.md must point to this scope. A feature is not complete merely because its mock screen exists.
