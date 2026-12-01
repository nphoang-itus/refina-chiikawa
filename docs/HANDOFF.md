# FinMirror — Implementation Handoff

## Decision and ownership

The product owner has accepted completing a reduced submission specification and will hand implementation to another team member and their coding agent. The owner does not know which host is ready. Provider readiness is delegated to the implementation agent's inspection and questions below. Do not block on the owner understanding infrastructure terminology.

Read in order: AGENTS.md → docs/SPEC-en.md (canonical) → docs/ARCHITECTURE.md → docs/CHECKLIST.md → this execution plan. The Vietnamese review copy is docs/SPEC-vi.md. SPEC-v2-* and docs/features/* are historical. The scope is two small flows with a shared real AI capability, not the previous M1–M9 product.

## Verified starting evidence

Repository inspection found a static prototype and authored content/config; backend application files were empty initializers, frontend had copy, and deployment/evaluation folders were placeholders. The prototype documents fictional data, mocked search and no LLM. These observations are not runtime validation and must be rechecked on the teammate's checkout.

On the inspected machine Python 3.12, Node and pnpm were available; uv was not on PATH. Existing Python libraries included FastAPI, uvicorn, boto3, httpx, PyYAML and pytest. The teammate's environment may differ. Configuration references do not establish that credentials exist, credit balances cover calls, models are available or a host is provisioned. No service call or deployment was performed as part of this specification handoff.

## Questions for the implementation agent

Inspect existing configuration, authorized environment and project resources first. Record only non-secret evidence below. If still blocked, ask the teammate responsible for credentials/deployment; do not paste keys, account identifiers or private values into this document.

| Question | Required evidence | Current answer |
| --- | --- | --- |
| Which LLM is usable for user text? | Current model/region, successful Vietnamese synthetic public request, no-training terms, approved credit coverage and configured hard cap | Unknown; verify. Existing config suggests Nova, but does not prove readiness |
| Which search service works? | Successful bounded query and fetched source excerpt from deployed runtime; quota/pay-as-you-go status | Unknown; verify existing Tavily configuration first |
| Which authorized host is ready? | Public HTTPS, server secrets, persistent SQLite storage, verified cost eligibility, slow-request/proxy timeout and restart procedure | Unknown; inspect existing team resources before choosing |
| Who owns access and final submission? | Named teammate roles and escalation route; no credentials in this file | Implementing teammate must assign |

Do not route user text to a provider configured as training on input just because it is free or accessible. Do not add billing or activate unapproved paid services to get past a deadline. A failed provider probe is a blocker to report honestly, not a reason to make a canned result look live.

## Execution schedule

Let T be actual implementation start. The official deadline currently published is 23:59:59 on 3 December 2026, GMT+7. Verify official changes before submission. Target submission is the earlier of T+22 hours and the official deadline minus two hours. Compress feature work if less time remains; preserve testing and asset preparation.

| Window | Outcome / gate |
| --- | --- |
| T to T+2h | Schemas agreed, public HTTPS health, approved LLM/search/source-fetch smoke from deployed runtime. Investigate blockers before polishing UI |
| T+2h to T+6h | Bounded live text-check vertical slice; evidence, unknown and incomplete states. If sources are unreliable, narrow the visible allowlist/scope |
| T+6h to T+10h | Two curated practice scenarios and grounded AI reflection integrated; immediate deterministic outcomes |
| T+10h to T+14h | Both flows on mobile, security/budget controls, focused tests and uncached live smoke |
| T+14h to T+18h | Feature freeze; independent user trials if available, held-out evaluation and blocking fixes only. Prepare submission assets in parallel |
| T+18h to target submission | Record actual app, export PDFs, package clean source, independently open files/URL and submit |
| Final reserved buffer | Upload/form failures and verifying receipt; no planned new features |

If access is not ready, build local practice and mocked API tests while the integration owner resolves it. By approximately T+6h, if live reading is still infeasible, surface a concrete scope decision: explicit curated-document comparison with count/date and outside-scope responses. This is a rescue option with reduced claims, not a pass for arbitrary live verification. Owner acceptance of that changed release claim is required; continue unaffected work in parallel. Do not defer the first deployment until the end.

## Parallel work boundaries

| Owner | Files and deliverable |
| --- | --- |
| Integration owner | Shared Pydantic schemas/sample response, main app, SQLite/session/quota/idempotency, shared config/copy arbitration, deployment and final checks |
| Backend agent | Verification/providers/rules/guardrails and mocked tests against agreed schemas |
| Frontend agent | New static home/practice/report screens, mobile states and agreed copy keys; no prototype imports |
| QA/content owner | Two scenarios, held-out cases, user trials, evidence spot checks and draft submission text |

Use isolated managed worktrees for coding agents and keep shared-file ownership explicit. Do not spend integration time resolving competing schemas. The primary agent should use high reasoning effort for evidence rules, contract decisions and failure review; routine copy/layout need not use extended reasoning. The separate teammate's model/tool availability must be checked, not assumed.

## Suggested demo (less than three minutes)

Show a beginner opening a supplied scenario, seeing hypothetical consequences before answering much, providing a reason and receiving one grounded reflection. Change the allocation/choice. Show a different scenario to illustrate transfer. Return home, enter a new phrasing of an actual public disclosure, expand a fetched exact excerpt and separate a price forecast from the event. Show the boundary for an unresolved claim. End with actual evaluation counts and the public URL. Label fictional/cached/new data and any edited waiting time.

## Definition of handoff complete

The teammate can identify exactly what to build, which old requirements are retired, which infrastructure questions remain open, how to test the result and what to submit. Specification completion does not mean implementation, live provider readiness, user validation or deployment is complete. Tick CHECKLIST only on observed evidence.
