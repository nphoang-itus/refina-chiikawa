# Agent Instructions — FinMirror Submission MVP

## Authority and task

The owner approved completing the reduced MVP handoff for another teammate to implement. Read docs/SPEC-en.md (canonical), docs/SPEC-vi.md (translation), docs/ARCHITECTURE.md, docs/CHECKLIST.md and docs/HANDOFF.md. This scope supersedes the earlier M1–M9 plan, broad v2 proposal and old stack requirements. docs/features/* and docs/archive/v1/* are historical background, not active contracts. Do not silently build their deferred features.

Build two independent mobile-first flows: a supplied fictional decision practice with virtual money and grounded reflection; and direct pasted-text public-evidence review. No login, broker simulator, ticker profiles, mastery dashboard, alerts or arbitrary URL input. HANDOFF.md contains provider/hosting questions that the implementation agent must investigate; the owner has not confirmed those services are ready.

## Implementation rules

- Python 3.12/FastAPI, one uvicorn worker, new static HTML/CSS/JavaScript on the same HTTPS origin, SQLite on verified persistent storage. No Next.js, separate Amplify frontend or Postgres requirement for this release.
- Prototype is visual reference only. Do not import its code or fictional knowledge engine into production. Reuse authored backend content/config/copy only after checking this MVP contract.
- Code validates money maths, source eligibility, verdict order, quotation spans, budgets and sessions. LLM extracts claims, chooses source sentence IDs and explains. It does not decide truth labels by itself.
- Only primary same-scope records from supported sources decide verdicts. Press is context in this MVP. Missing public evidence is not refutation; failed search is not a completed unknown search. Never transfer event confirmation to a price forecast or sender authenticity.
- Excerpts are built from fetched text by code. No generated quotes, no snippet presented as a read source, no fake progress or pinned results described as live.
- User text and derived claims only use configured providers whose verified terms exclude training on submitted data. Keys stay server-side; do not expose secrets in output, logs, commits or submission ZIP.
- Credit/free use only within confirmed authorization. No new paid provider, billing method or non-credit charges without owner permission. Reserve and cap usage before calls; enforce anonymous abuse limits.
- Structured outputs and versioned prompts; no unnecessary sampling parameters. Treat fetched content as untrusted data; validate destination IPs/redirects, escape rendering and block internal-network fetches.
- No buy/sell recommendations, price targets, approval/safety badges, real trading, personality diagnoses or invented impact claims. All generated prose passes the recommendation filter. Fixed UI copy stays in frontend/src/copy/vi.json.
- New invented rumors use fictional organisations with explicit simulation labels. Do not fabricate rumors about real companies. No MoMo brand assets.
- Session-private snapshots, reset and expiry; no cross-user caching of private inputs or derived claims. Store short excerpts/URLs/dates, not full articles.

## Work and verification

Inspect the current checkout and existing resources before asking technical questions already answerable locally. A configuration entry or checked box is not proof that a service works. Start with the deployment/provider feasibility gate in HANDOFF.md; continue local UI/practice independently if external access is blocked.

Use the active CHECKLIST IDs. Test rule/guardrail and verification behaviour using fixed documents and mocked providers. Live checks are separate, opt-in and spend only authorized credits. Record exact tested setup/start/check commands; never describe unexecuted tests or deployment as passing. Mark tasks complete only with evidence. Report outcomes and blockers to the owner in Vietnamese.

Use existing tooling: Python uv/pyproject, ruff, mypy, pytest; pnpm only if frontend tooling is actually needed. Verify/install approved tools into allowed locations as necessary. Do not add a package ecosystem merely for static pages.

Code, comments and technical docs are English; UI copy and the explicit SPEC-vi.md translation are Vietnamese. When canonical product behaviour changes, mirror SPEC-vi.md in the same change and reconcile architecture/checklist/copy. SPEC/feature/architecture documents contain no delivery dates, deadlines or hour plans; keep scheduling in HANDOFF.md.

## Git and parallel work

Check the working tree before changes; preserve unrelated user work. Do not pull over local changes or start network Git operations merely to follow an obsolete checklist. Reuse the suitable current checkout unless isolation is needed. For parallel coding, use managed create_worktree when available, separate branches/worktrees and explicit file ownership. One integration owner owns shared schemas, config, copy, storage and deploy. Do not spawn agents unless the owner requests delegation or parallel agents; the current session authorizes agent assistance for this strategy/handoff.

Do not commit, push or merge unless the owner asks. Never force-push main, rewrite history or delete unmerged branches without authorization. Report unrelated problems instead of expanding scope. Keep main runnable when implementation exists. Do not create CLAUDE.md or CLAUDE.local.md; this file is the shared instruction source.
