> Historical broader proposal. Superseded by [SPEC-en.md](SPEC-en.md) and [SPEC-vi.md](SPEC-vi.md). Not the implementation scope.

# FinMirror — Beginner Investment Learning and Decision Practice

Status: Proposed v2. This document is a reviewable replacement proposal for SPEC-en.md, not an implemented product contract. SPEC-en.md and its feature files remain the current implementation reference until this proposal is adopted. Vietnamese counterpart: SPEC-v2-vi.md.

## 1. Goal

FinMirror helps people who have never invested understand basic concepts, examine information and practise explaining decisions with virtual money. The assistant chooses a useful next learning step, checks public evidence when relevant and helps users recognise uncertainty before acting.

Success is demonstrated understanding and more deliberate decisions, including waiting or choosing not to participate. Trade volume, confidence and simulated returns are not learning outcomes.

The primary contest topic is AI Assistant. Anti-Fraud is a supporting capability across the journey. This is a product positioning choice, not a contest requirement.

## 2. Problems and hypotheses

| Problem | Product response | Validation required |
| --- | --- | --- |
| A complete beginner does not know a ticker or what to ask | Start with a learning goal and a guided scenario | Observe whether beginners finish without facilitator help |
| Some users trust their own judgement or their source and will not seek a fact-checking application | Embed reflection in learning and simulated decisions; do not rely on voluntary verification as the main entry point | Test willingness to pause and inspect evidence in a realistic scenario |
| A claimed leak feels valuable precisely because few people supposedly know it | Explain the exclusivity claim and examine reasoning under uncertainty, even when no public confirmation exists | Test whether users distinguish privileged-access claims from evidence |
| A real early disclosure and a fabricated leak can both lack public evidence | Separate truth status, search coverage, persuasion signals and decision reflection | Test unresolved, later-confirmed and later-refuted examples |
| Passing a quiz or finding one true fact can create false confidence | Require transfer to a different scenario and show remaining unknowns | Compare performance on equivalent unseen scenarios |

These are hypotheses, not measured prevalence claims. Do not describe everyone exposed to a scam as overconfident or blame victims. Confidence is optional self-report about a decision, not a personality diagnosis.

## 3. Audience and access

Primary users are Vietnamese-speaking adults beginning to learn about investing, including those with no ticker knowledge and those attracted by a tip from a trusted person or group.

Three home entries:

1. “Tôi chưa biết bắt đầu từ đâu.”
2. “Tôi muốn tập ra quyết định.”
3. “Tôi có thông tin muốn xem lại.”

The first two entries must work without pasted news. Verification is also directly available. The product is a standalone web application; it cannot observe external chats, broker orders or real transfers. Such integrations are outside the MVP. Distribution through trusted education or finance channels is a hypothesis requiring testing, not a claimed integration.

## 4. Core journey

1. Ask the learning goal and familiarity using a short, skippable onboarding. “Chưa biết” is a valid answer.
2. Offer a curated beginner scenario or let the user supply information.
3. Ask what they would do and why. An optional confidence response may be skipped.
4. Select one useful intervention: a clarifying question, concept explanation, source check, lesson or alternative scenario.
5. Show what is known, unknown and outside the check's scope. For purported leaks, explain what public research can and cannot establish.
6. Let the user revise, inspect evidence, wait, decline or confirm a simulated action.
7. Assign a short relevant lesson where useful, then use a different scenario to assess transfer.
8. Save the decision, explanation and demonstrated learning in Journey.

A user can finish a useful session without a ticker or a trade. Lesson completion is not required to keep exploring.

## 5. MVP scope

| ID | Feature | Required behaviour |
| --- | --- | --- |
| M1 | Information and uncertainty review | Analyse pasted claims; inspect public evidence; explicitly handle purported early leaks |
| M2 | Guided stock exploration | Explain a declared supported universe in plain language, with progressive evidence disclosure |
| M3 | Persuasion and fraud-pattern review | Highlight grounded textual signals separately from truth verdicts |
| M4 | Decision Mirror and simulation | Reflect on information, reasoning and downside before an explicitly confirmed virtual action |
| M5 | Contextual learning | Curated foundation and gap lessons, immediate practice and unseen transfer scenarios |
| M6 | Beginner onboarding and learning profile | Select an accessible starting point and track separate demonstrated competencies |
| M7 | Journey | Record checks, decisions, uncertainty and competency evidence, including waiting and declining |
| M8 | Judge-ready experience | Online access, resettable isolated accounts, transparent samples and working fresh inputs |
| M9 | Evaluation | Evaluate verification, uncertainty handling, learning transfer and usability |

MVP foundation competencies: facts versus forecasts, public evidence and its limits, possible losses, concentration, and exclusivity/urgency persuasion. Deliver one complete beginner journey before expanding content.

Deferred: background news monitoring, external share integrations, open-ended cited Q&A, public registration and a long curriculum. Rechecking is user-triggered in the MVP; no automatic future alert is promised.

Out of scope: real-money trading, access to private groups or non-public corporate information, leak sourcing, profit prediction, buy/sell advice, price targets and personality diagnosis. No simulated-return leaderboard.

## 6. Information-review contract

### 6.1 Claim extraction

Extract atomic claims with original-text spans, entities, event time, qualifiers and claim type. Preserve “allegedly”, “expected”, and the distinction between a plan, approval and completed event.

A future event is not automatically a forecast: “a board has approved an acquisition” is a checkable present claim, while “the price will double” is a forecast. Neither the alleged acquisition nor a genuine disclosure verifies the price forecast.

### 6.2 Independent output dimensions

| Dimension | Values / content |
| --- | --- |
| Claim truth status | Confirmed, Refuted, Conflicting, Not enough evidence; Opinion/Forecast have no truth verdict |
| Public-evidence coverage | Sufficient for this verdict, Limited, No relevant public evidence found, Check incomplete |
| Unresolved reason | No public corroboration, conflicting evidence, missing dates, unavailable source, timeout, unsupported scope; multiple reasons allowed |
| Persuasion signals | Exclusive-access framing, secrecy, urgency, guaranteed returns, payment request, claimed authority; each grounded in an input span |
| Decision reflection | User's rationale, uncertainties, stated downside and optional confidence |

None of these dimensions substitutes for another. A manipulation signal is not proof of falsity or fraud. No signal is not proof of safety. Confidence does not affect truth verdicts.

### 6.3 Public-evidence rules

- Code computes verdicts from validated evidence. LLMs extract claims, select source sentence IDs, classify stance and explain.
- Evidence must concern the same entity, event, time and scope. General background, an older similar deal, a missing announcement and a failed search do not refute a specific leak.
- Confirmed: a relevant authoritative primary record supports the claim without unresolved equivalent primary contradiction; otherwise two independent eligible press origins support it without relevant contradiction. Display the evidence basis explicitly; press corroboration is not issuer confirmation.
- Refuted: equivalent relevant primary counter-evidence, or two independent eligible press origins with direct counter-evidence and no primary evidence. Absence of a result never qualifies.
- Conflicting: eligible evidence directly supports and contradicts the same proposition; explain dates, authority and any superseded record. An official denial plus contrary relevant reporting is disclosed as contested rather than silently discarded.
- Otherwise: Not enough evidence. Partial or failed checks retain an explicit incomplete flag even when some claims have a supported verdict.
- Source eligibility depends on authority for the specific claim as well as a curated domain list. An issuer can document its disclosures; it cannot establish guaranteed future returns or authenticate a forwarded sender merely by existing.
- Syndicated articles and reports repeating one anonymous origin count as one origin. Three articles repeating “an insider says” do not independently verify the underlying event.
- Store source publication time, retrieval time, origin and relevant excerpt. Undated evidence cannot establish a time-sensitive event's chronology without another reliable event date. Freshness follows event relevance, not a universal expiry that erases historical evidence.
- Quotations are built from fetched text by code. Keep only short excerpts, links and dates. Tier-3/social material can explain a rumor's origin but never establish its truth.

### 6.4 Purported early leak flow

1. Identify the underlying event, alleged access and requested action separately.
2. Ask at most one optional question when needed: “Thông tin này nói sự kiện sẽ xảy ra khi nào?” Do not request confidential documents or identities.
3. Search accessible primary records and independent reporting within a bounded budget.
4. If unresolved, say: “Chưa có đủ bằng chứng công khai để xác nhận hoặc bác bỏ thông tin này tại thời điểm kiểm tra.”
5. Explain that restricted access is a claim made by the sender, not evidence. Do not imply that waiting guarantees the truth will become knowable.
6. Offer reflection: “Nếu thông tin này sai, quyết định của bạn sẽ bị ảnh hưởng thế nào?” and “Bạn cần thêm bằng chứng gì để thay đổi quyết định?”
7. Offer wait, inspect sources, try a downside scenario or continue a clearly labelled simulation. Do not provide tactics for exploiting purported inside information.

User-triggered rechecks create new snapshots linked to the old one. Preserve earlier unresolved results. A later official event does not prove that a sender had advance knowledge, that a message was authentic or that its promised return was justified.

### 6.5 Example report

Input: a fictional VIP group claims a company has secretly approved a deal and its stock will double. It urges action before public disclosure.

Output: approval claim unresolved if no relevant public record exists; doubling labelled Forecast; exclusivity and urgency highlighted from exact spans. The report states the search boundary and invites the user to test the downside. It does not label the deal false solely because it is unpublished.

## 7. Decision Mirror

Three separate panels: information checked; reasoning to examine; downside and unknowns. A verified fact never automatically validates a trade.

- Ask for the user's reason without requiring specialist terminology.
- Draw attention to unsupported premises, forecast-as-certainty, concentration and exclusivity-as-proof using traceable input spans or simulated portfolio calculations.
- Findings are contextual observations, not diagnoses. Optional confidence is compared with articulated evidence only for reflection.
- A configurable concentration threshold, initially 30%, is an exercise rule, not a universal suitable allocation.
- A hold is a review pause inside a simulation. Users may revise, continue, wait or decline; all choices require an explicit action. Never auto-execute after a check.
- Default virtual capital is 100,000,000 VND. Display value as a percentage alongside VND and explain order units. Prices are dated reference prices with declared rights or clearly simulated values.
- Transaction feasibility checks are separate from learning prompts. Infeasible virtual orders cannot execute; unresolved information can be explored with explicit acknowledgement of the remaining uncertainty.
- No approval badge, readiness-for-real-investing score or return-based learning reward.

## 8. Learning and agent behaviour

Learning profile tracks competencies separately from explanation preferences and optional decision confidence. A quiz score is not financial risk tolerance.

Curated lessons explain why they were selected. Track viewed, practised and demonstrated-on-a-new-scenario separately. Repeated gaps receive concrete, non-shaming feedback.

The agent chooses one next action from a schema: ask, explain, verify, open_lesson, practise, reflect. It returns a reason linked to observed answers and competency gaps. Code validates action availability, permissions, cost and evidence references. If the agent fails, offer the next curated beginner step.

Verdicts and evidence do not change with language level or user confidence. Adaptation changes explanation and the next learning activity.

## 9. Shared safeguards and UX

- Vietnamese UI from 360 px; plain summaries first, evidence on expansion, glossary at point of use.
- No buy/sell recommendations or price targets in generated output. Apply prompt restrictions and output validation. UI distinguishes source checking from decision endorsement.
- User text and derived claims use only configured providers that do not train on submitted input. Consent explains providers and external processing; declining AI processing offers curated local scenarios without sending user text to external services.
- Do not collect actual balances, account credentials or private-group access. Confidence and learning questions are skippable. Users can delete their stored learning history.
- Licence checks identify the activity and relevant authority before selecting a registry. Missing records mean not verified; a valid licence does not authenticate a message or sender.
- Fraud-pattern quick checks work without an LLM. General news about a scam or a quotation criticising a promise is not automatically treated as the sender making that promise.
- Use fictional organisations for invented rumors, clearly labelled “TIN ĐỒN MÔ PHỎNG”. Do not fabricate rumors about real companies.
- Backend-only provider calls, bounded search and credit budgets, validated structured outputs, versioned prompts and explicit error states. No unapproved paid provider or real-money charge.
- Share reusable public evidence caches only. Raw user text, private report associations, decision reasons and learning profiles remain user-scoped; no cross-user semantic search over private inputs.
- Reports show checked_at, coverage, limitations and whether the result is a pinned sample. Cached or pinned data is never described as a fresh search.

Required unresolved copy: “Chưa đủ bằng chứng không có nghĩa là tin sai, và cũng không có nghĩa là tin đáng tin.”

Required simulation copy: “FinMirror hỗ trợ học và kiểm tra thông tin, không đưa ra khuyến nghị mua hay bán. Mọi giao dịch ở đây dùng tiền ảo.”

## 10. Acceptance criteria

| ID | Minimum acceptance |
| --- | --- |
| M1 | No-public-record leak stays unresolved; irrelevant background cannot refute it; timeouts show incomplete coverage; source excerpts are verbatim; later snapshots preserve prior results |
| M2 | A beginner can explore without entering a ticker; supported scope is explicit; unsupported tickers get an honest response |
| M3 | Exclusivity and urgency point to exact spans; these signals never alone determine truth or label a sender fraudulent; neutral quoted reporting is covered by tests |
| M4 | Confirmed facts do not auto-execute an order; unresolved claims produce reflection, not a false-news label; wait/decline are saved; infeasible orders remain blocked |
| M5 | Foundation lessons are accessible before an order; a different scenario tests transfer; quiz pass alone never marks a competency demonstrated |
| M6 | Skipping onboarding still starts a useful beginner journey; changing explanation style leaves verdicts unchanged; confidence is optional |
| M7 | Shows rationale, unknowns, decisions and competency evidence; no P&L-based progress score; private histories are isolated and deletable |
| M8 | Resettable judge accounts work online; one beginner journey and a fresh input run end to end; pinned samples are labelled; failure fallbacks are usable |
| M9 | Versioned evaluation includes genuine-early, fabricated, contested and technically incomplete cases; reports learning transfer and usability with sample sizes and limitations |

## 11. Evaluation and submission

Keep development cases separate from held-out evaluation. Ground truth includes an as-of time and evidence: a real event revealed later can correctly be unresolved at the original check. For temporal cases, restrict evaluation evidence to records available at that snapshot; disclose retrospective retrieval limitations.

Measure false confirmation and false refutation, per-class results, coverage, quotation integrity, origin grouping and end-to-end latency. Evaluate handling of unknowns separately from final event truth. Measure scenario completion without help, transfer performance, evidence inspection and reasoned decisions. Do not claim scam losses prevented from a simulated pilot.

Compare the guided journey against a basic paste-to-check flow if feasible. Optional confidence helps investigate calibration; it is neither proof of competence nor a success metric alone. Report pilot size, method and failures honestly.

Submission: working public product; one-page PDF guide; source ZIP and README with setup, dependencies, AI tools, pre-existing assets and data rights; at most ten PDF slides; at most three minutes of actual product video. Follow the official submission and freeze rules. Demo unresolved news as well as supported evidence and show a beginner applying a concept in a new scenario.

## 12. Adoption and migration

Adopt this proposal by replacing SPEC-en.md and mirroring SPEC-vi.md, then update M1–M9, ARCHITECTURE, CHECKLIST, copy and prototype together. Existing implementation must not silently be claimed to satisfy v2.

Priorities: onboarding and one complete journey; uncertainty and verdict changes; Mirror and lesson transfer; evaluation and judge experience. Do not expand integrations or alerts before this path works.

Official references: https://techday.momo.vn/topic.html and https://techday.momo.vn/assets/docs/the-le-cuoc-thi.pdf. Product hypotheses and proposed evaluation methods above are team choices, not official judging weights.
