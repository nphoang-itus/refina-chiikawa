# FinMirror

FinMirror helps beginners try an investment decision with virtual money and inspect the public evidence behind investment information. It is an independent MoMo Tech Contest entry, not a MoMo product.

**Status: MVP scope accepted for implementation; no live product or provider readiness is asserted here.** Existing static prototype and authored content are references. Production code, deployment and test evidence must be completed by the implementing teammate.

## Handoff

1. Read [AGENTS.md](AGENTS.md).
2. Read [canonical SPEC](docs/SPEC-en.md) or [Vietnamese SPEC](docs/SPEC-vi.md).
3. Follow [architecture](docs/ARCHITECTURE.md), [active checklist](docs/CHECKLIST.md) and [handoff questions/execution plan](docs/HANDOFF.md).

The accepted release contains two independent entries: supplied fictional practice with hypothetical outcomes and one AI reflection; direct pasted-text checking with actual bounded search, read sources and exact excerpts. No login or prior lesson is required.

The architecture target is one Python/FastAPI app serving new static mobile pages and APIs, one eligible LLM, one search provider, SQLite and one authorized HTTPS host. Provider access, credit coverage and hosting must be verified. Never assume configured credentials/model identifiers work. Secrets remain outside the repository and source ZIP.

The previous SPEC and architecture/checklist are saved in docs/archive/v1/. docs/features/* and SPEC-v2-* are historical proposals/reference only, not extra build requirements. The prototype remains a mocked visual reference and must not be imported as production code.

## Setup and release evidence to fill during implementation

No runnable application commands have been validated for this MVP yet. The implementation teammate must replace this section with actual tested environment setup, dependency install, server start, test/lint/type-check commands, environment-variable names without values, persistent storage path, public URL, reset/expiry and restart instructions.

Before submission, declare all libraries and licences; AI tools used during development and runtime; pre-existing assets; source/data permissions; actual evaluation counts and failures; source scope; fictional/cached/live distinctions; provider limits and operations-only switches. Package no keys, private databases, user text or hidden local configuration.

No buy/sell advice, price targets, real-money transactions, promised returns or fabricated impact metrics. Missing evidence is not proof of falsity. An incomplete search is not a completed verification.
