# FinMirror — MVP Architecture

Status: implementation target, not verified runtime. Product authority: [SPEC-en.md](SPEC-en.md). Previous architecture is archived in archive/v1/ARCHITECTURE.md and does not impose dependencies on this release.

## System

Browser → one public HTTPS origin → FastAPI (one uvicorn worker) → one eligible LLM adapter, one search adapter and bounded HTTP source fetcher. FastAPI also serves newly written mobile HTML/CSS/JavaScript. SQLite resides on a verified persistent volume. No account system, scheduler, full broker simulator, separate frontend hosting, Next.js build or Postgres is required.

The host is deliberately unresolved until the implementation agent verifies existing access, credit/free eligibility, TLS, environment secrets and disk persistence. Never assume the configured AWS references prove provisioned infrastructure. Prefer an already usable authorized host rather than creating a second platform. If TLS terminates at the platform, do not add another proxy; if not, configure a standard HTTPS terminator. Verify slow-request behaviour and set the backend deadline below the proxy/platform timeout with a response margin; reduce the default 90 seconds if necessary. Preserve quota/idempotency accounting after client disconnects. Record the final choice in HANDOFF.md and README.

## Ownership and layout

| Path | Responsibility |
| --- | --- |
| backend/app/main.py | FastAPI composition, static assets, health and origin/session middleware |
| backend/app/api/ | Validated practice, review, recheck, session endpoints |
| backend/app/verification/ | Extraction → bounded search → source fetch → sentence selection → code verdict → guarded explanation |
| backend/app/providers/ | Single LLM adapter, single search adapter, HTTP fetcher |
| backend/app/rules/ | Maths, source eligibility, verdict order, signal/span checks |
| backend/app/guardrails/ | Recommendation filter, fetch destination validation, input/output constraints |
| backend/app/db/ | SQLite schema/init, session ownership, idempotency, quota reservation and expiry |
| backend/config/ | Validated source allowlist, provider/model references, request and budget caps |
| backend/content/ | Two curated fictional scenarios and practice copy |
| backend/prompts/ | Versioned structured prompts |
| frontend/ | New static entry, styles and scripts; src/copy/vi.json is the shared copy source |
| backend/tests/ | Mocked rule/API/integration tests with fixed documents |
| benchmark/ | Small versioned evaluation cases and recorded actual results |
| infra/ | Minimal deployment definition, persistent mount and environment example |

Use Python 3.12 and existing project tooling (uv/pyproject, ruff, mypy, pytest); verify availability before recording commands. A tool install must use an approved registry and stay inside project/authorized locations. Frontend needs no build framework or package dependency just to render. Do not import prototype code.

## Request processing

Practice maths is local for immediate feedback and revalidated server-side. AI reflection uses a validated input span; no valid span means neutral authored fallback. Fictional practice never searches real company news.

Review requests are bounded synchronous requests; no fake progress, SSE infrastructure or task queue. A pending idempotency record prevents duplicate processing on practice, review and recheck calls. Client timeout exceeds backend deadline by a small margin; never automatically retry an uncertain POST with a new key. Recheck is explicit, resubmits original text/consent and creates a new immutable snapshot after matching its normalized digest. If original text is lost, ask for it again rather than reconstructing it from claims.

Use one batched structured evidence-selection call where possible; avoid one LLM call per sentence. Full source text is transient. No model-generated quotes. Final verdict is deterministic over validated same-scope primary evidence. Conservative rejection of uncertain relevance is preferable to false confirmation. All generated prose passes the recommendation filter.

## Minimal storage

- sessions: hashed opaque token identifier, created/expires timestamps; no email.
- review snapshots: session ID, prior ID, normalized input SHA-256 digest, checked time, private serialized report and expiry. Do not store the whole pasted input; short claim/signal spans may appear inside the private report.
- idempotency: session, endpoint, key, request digest, pending/done/failure state, result reference and expiry. Reusing a key with a different payload fails.
- usage/reservations: provider, period, session, reserved/settled usage and status. Reserve worst-case budget atomically before each call; uncertain calls retain conservative reservation.

Do not put private text in globally reusable cache keys/logs or return private cached results cross-session. Public source metadata can be cached separately. Enforce retention on access and bounded cleanup during writes; a scheduler is not necessary. Reset/expiry makes private data inaccessible and deletes records according to the declared retention policy.

## Deployment and observability

Serve HTTPS only in release; secure session cookie, origin checks, escaped output, input size limits, per-session/IP throttling, bounded concurrency, global provider caps and a server-side AI kill switch. Health performs no provider calls. Log request IDs, step timings, error types and usage only. Keep secrets in server environment/approved secret storage and out of the ZIP.

Allowlist fetching includes public-address validation before connections and redirect destinations, DNS-rebinding protection, size/time/content-type limits, and no arbitrary pasted-URL fetch. If an unsafe or unreadable source is skipped, preserve that limitation in the report.

Ship a tested fresh setup command, environment-variable names without values, persistent disk path, production start command and shutdown/restart instructions in README. No command in this document is claimed tested. Platform verification and live smoke checks are separate from mocked tests.
