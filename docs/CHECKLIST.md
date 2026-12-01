# FinMirror — MVP Implementation Checklist

Status: all implementation below is unverified. Tick an item only with evidence of completion. Product contract: SPEC-en.md. Execution timing: HANDOFF.md. Legacy checklist is archived in archive/v1/CHECKLIST.md; do not continue its phases for this release.

## A. Feasibility and contracts

- [ ] A1 Read AGENTS.md, SPEC-en.md, ARCHITECTURE.md and HANDOFF.md; acknowledge superseded features.
- [ ] A2 Inspect actual code/tool availability and credit/provider access without exposing keys; answer the handoff questions with non-secret evidence.
- [ ] A3 Verify an authorized HTTPS host, environment secrets, persistent disk and cost coverage; record actual blockers.
- [ ] A4 Agree Pydantic request/response schemas and a shared sample report before parallel work.
- [ ] A5 Public /healthz works without spending credit. From deployed runtime, complete one synthetic public-input LLM → search → fetch → exact excerpt smoke test.

## B. Independent implementation lanes

- [ ] B1 New mobile home with two independent actions; no login/onboarding gate; centralized Vietnamese copy.
- [ ] B2 Two fictional scenarios, budget/allocation presets, deterministic favourable/adverse outcomes and wait/decline; clear hypothetical labels.
- [ ] B3 Optional reason presets/custom reason; one span-grounded AI reflection and question, with labelled local fallback.
- [ ] B4 Text check form, consent, caps, real loading, duplicate protection and URL-only explanation.
- [ ] B5 One eligible structured LLM adapter; one search adapter; source allowlist and bounded safe HTML fetcher.
- [ ] B6 At most two checked Facts; forecasts separate; validated sentence excerpts, source authority/time match and deterministic primary-evidence verdicts.
- [ ] B7 Report summary, evidence expansion, contradictions/context, checked time and complete/partial/unavailable coverage.
- [ ] B8 Exact persuasion spans; no truth verdict based solely on exclusivity/urgency; recommendation filter with neutral fallback.

## C. Integration and safe operation

- [ ] C1 Secure anonymous session, origin checks and isolated SQLite snapshots; explicit fresh recheck, expiry and reset.
- [ ] C2 Atomic worst-case usage reservation, provider/session/IP caps, concurrency bounds, idempotency and AI kill switch.
- [ ] C3 No raw-text/key logs; output escaped; source redirects/IPs/content limits validated; no arbitrary URL fetch.
- [ ] C4 Both flows work on public HTTPS from a fresh mobile session; slow-request deadline fits platform/proxy limits, disconnect/retry does not double-spend, and learning remains useful when AI/search is unavailable.

## D. Verification

- [ ] D1 Maths/input validation, wait/decline, choice changes and authored fallback tests pass.
- [ ] D2 Evidence tests cover bad IDs, wrong date/event, same origin, press-only context, direct support/refutation/conflict, missing disclosure and forecast separation.
- [ ] D3 Error tests distinguish incomplete searches, no relevant evidence, busy provider and cap-reached unverified claims.
- [ ] D4 Session isolation/reset/expiry, concurrent quota and idempotency tests for practice/review/recheck pass; lost-text recheck asks for original text and changed digest fails; no unauthorized user-text provider fallback.
- [ ] D5 Actual formatter/lint/type and test commands are recorded and executed; report actual outcomes, not placeholders.
- [ ] D6 One fresh phrasing outside samples uses live AI/search/source reading on deployment; evidence URLs and excerpts manually checked.
- [ ] D7 Seven held-out content cases and one separate injected retrieval failure evaluated with as-of source basis; actual counts/latency recorded.
- [ ] D8 User testing conducted and reported honestly, or explicitly marked not performed. No invented impact numbers.

## E. Handoff and submission

- [ ] E1 README contains actual tested setup/start commands, environment names, host, scope, limitations, AI tools, libraries, assets and data rights.
- [ ] E2 ZIP excludes secrets/private databases and can run from a clean extraction following README.
- [ ] E3 One-page A4 PDF guide, up-to-ten-page PDF slides and under-three-minute MP4 from running product are readable/playable and truthful.
- [ ] E4 Another person opens the public URL/assets in a clean session outside the developer machine; verify both flows and an uncached input.
- [ ] E5 Submit all required assets, retain confirmation and freeze the submitted release. No post-deadline product update without official permission.

Optional expansion is prohibited until the above release path works. A curated corpus rescue changes the declared product scope; it does not satisfy the live-check criterion by itself.
