# AGENTS.md

Instructions for every coding agent (and human) working in this repository. Read this file first, then the documents it points to.

## 1. What this project is

refina is a desktop-first web app (still usable on phones) with two independent flows, usable as a guest; Google sign-in is optional and only keeps learning progress:

- **“Thử trước khi đầu tư”**: a learning path. Practise a decision with virtual money in about ten fictional lessons, then in reviewed real past events with cited sources and historical prices; get an optional AI reflection, an AI lesson built from authored notes, and a quiz graded by code that drives per-topic mastery.
- **“Kiểm tra thông tin”**: paste a Vietnamese investment message, check up to two Facts against allowlisted primary sources with exact excerpts, and see persuasion signals.

It never gives buy/sell advice, price targets or safety approvals, and never handles real money.

## 2. Documents and their authority

| Order | Document | Owns |
| --- | --- | --- |
| 1 | [docs/SPEC-en.md](docs/SPEC-en.md) | Scope, behaviour, acceptance. Canonical. [docs/SPEC-vi.md](docs/SPEC-vi.md) is its Vietnamese translation |
| 2 | [docs/features/](docs/features/README.md) F1–F10 | Detailed behaviour, API contracts, copy keys, acceptance tests per feature |
| 3 | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Structure, technology, configuration, data model, deployment, feasibility record |
| 4 | [docs/CHECKLIST.md](docs/CHECKLIST.md) | Work order: phases P0–P12 and task IDs |
| 5 | This file | How to work |

A lower document never overrides a higher one. If they disagree, stop and report the conflict (see §5); do not pick one silently.

## 3. Before you start a task

1. Read the CHECKLIST task and every document section it references.
2. Inspect the repository and the available environment yourself before asking the owner a technical question (SPEC §9). Configured credentials are references, not proof of access.
3. Check that the task's dependencies (CHECKLIST phase overview) are done, or that you can work against mocks.
4. If the task is unclear, missing steps, or conflicts with a document, follow §5 before writing code.

## 4. Working rules

### Scope

- Build only what the SPEC and feature files describe. No extra features, providers, pages or services.
- A task is done only when its **Done when** holds, the matching feature acceptance tests pass, and `scripts/check.sh` passes. A screen not wired to the real API is not done.
- Tick the task in `docs/CHECKLIST.md` in the same change that completes it.

### Git

- One branch per CHECKLIST phase: `phase/<n>-<slug>` (for example `phase/3-safety-budget`), created from the latest `main`. One commit per task on it, subject starting with the task ID (`P3.7 Add safe fetcher`). Do not merge after every task.
- Merge the phase branch into `main` (no squash) when the phase's tasks are done and `scripts/check.sh` passes, or when the owner asks. `main` must always run.
- Docs-only changes may go straight to `main`.
- Parallel agents each use their own worktree and branch, merged into the phase branch.
- Commit, push or merge only when the owner asks. Never force-push `main`. Never delete a branch that is not merged without asking.
- Commit messages in English, imperative.
- There is no CI: run `scripts/check.sh` before every push and report its result honestly. If something fails or was skipped, say so.

### Secrets, money and data

- Never commit, print, log or paste secrets (keys, tokens, account IDs). Local keys live outside the repo; the server uses `infra/.env` (mode 600). Only `infra/.env.example` with names is committed.
- Use AWS credits and free plans only. Never enable a paid plan, pay-as-you-go, a payment method or a new paid service without the owner's explicit approval. Tavily pay-as-you-go stays off.
- Anything that spends credit (live smoke, evaluation, feasibility calls) is opt-in, small and within the configured caps.
- User text and claims go only to providers with `trains_on_input: false`. Never add a fallback to a provider that trains on input.
- Never store pasted text or raw IPs. Store reasons only for a signed-in user with reason-storage consent (F8). Never log any of them (F6).
- Store no profile data from Google: only the keyed hash of the subject identifier (F8).

### Product guardrails

- No buy/sell recommendation, price target, approval or safety wording in any generated or written text. Verdicts and labels come from fixed copy, not from the LLM.
- No MoMo name, logo or branding anywhere in the product, slides or video.
- All companies, people and tickers in fictional lessons are invented and labelled.
- Real companies appear only in reviewed real-event content (F10), every sentence cited with an exact excerpt. Never generate facts about a real company at runtime.
- Never invent metrics, test results, user-testing outcomes or impact numbers.

### Code

- Backend: Python 3.12, FastAPI, SQLite as in ARCHITECTURE. Frontend: React + Vite + TypeScript + Tailwind, with small own components (no component library). Do not add libraries outside ARCHITECTURE §2 without asking (§5).
- Tests never open a network connection (`pytest-socket`); providers are mocked.
- Every visible string comes from `frontend/src/copy/vi.json`. Never render HTML from data (`dangerouslySetInnerHTML` is banned).
- Numbers marked *(config)* in the features live in `backend/config/*.yaml`, not in code.

### Language

- Code, comments, docs, commit messages: English.
- Product copy: Vietnamese.
- Replies to the owner: Vietnamese.
- When the SPEC changes, update `SPEC-en.md` and `SPEC-vi.md` in the same change.
- Docs contain no dates, deadlines or milestones.

## 5. Proposing changes to the documents

The documents are expected to be incomplete in places. While working, if you find that something is **missing, wrong, unclear, contradictory or not feasible**, you may propose an addition or change. For example: while doing P1 you discover that a primary source needs an extra verification step, or that a phase needs a task the CHECKLIST does not list.

**You must ask the owner before editing any document.** The process:

1. **Stop** the affected part of the work (continue unrelated parts if possible).
2. **Report** to the owner, in Vietnamese:
   - what you found and the evidence (non-secret);
   - which document and section is affected;
   - the exact change you propose (new task, changed rule, new number), and its impact on other documents;
   - alternatives, with your recommendation.
3. **Wait for approval.** Do not edit SPEC, feature files, ARCHITECTURE, CHECKLIST or this file without it.
4. **Apply** the approved change to every affected document in one change, keeping the hierarchy consistent (a SPEC change may require feature, ARCHITECTURE and CHECKLIST updates; SPEC-en and SPEC-vi together).
5. **Then continue** the task.

Exceptions that need no approval:

- Ticking a completed CHECKLIST task.
- Recording feasibility evidence in ARCHITECTURE §13 (non-secret results of P1 and P9.7).
- Fixing typos or broken links that do not change meaning.

New CHECKLIST tasks get the next free ID in their phase (for example `P1.9`); existing IDs never change.

## 6. When to stop and ask

- A document conflict, a missing step or an infeasible requirement (§5).
- Any action that would spend money outside credits, enable a paid feature, or exceed a configured cap.
- A feasibility gate failure (CHECKLIST P1.8): no primary source can be found and read.
- Anything destructive or outward-facing: deleting data or branches, changing cloud resources, deploying, submitting.
- A request to store more user data than the SPEC allows.

## 7. Commands

Run the development commands from the repository root. See [README.md](README.md) for setup.

| Purpose | Command |
| --- | --- |
| All checks before push | `scripts/check.sh` |
| Backend dev server | `cd backend && uv run --locked uvicorn app.main:create_app --factory --reload` |
| Frontend dev server | `cd frontend && pnpm dev` |
| Kill switch | `python -m app.ops kill-switch on|off|status` |
| Usage today | `python -m app.ops usage` |
| Evaluation (spends credit) | `python -m app.eval --cases ../eval/cases.yaml` |
| Deploy (on the server) | `git pull && docker compose up -d --build` in `infra/` |

## 8. Reporting back

At the end of each task, tell the owner:

- what was done, with task IDs;
- what `scripts/check.sh` returned;
- anything skipped, mocked or not verified;
- any proposed document change still waiting for approval;
- the next task you suggest.
