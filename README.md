# FinMirror

FinMirror is an AI assistant for young first-time investors in Vietnam. Before someone acts on a tip, it checks the information for them and shows the evidence:

- **Rumors and investment invitations:** splits a pasted message into claims, searches and reads sources, and gives each claim a verdict with verbatim excerpts. It also flags fraud signals and checks whether a named fund or company is licensed.
- **Ticker profiles:** answers a fixed set of questions about any Vietnamese stock ticker (latest disclosure, earnings, corporate events, exchange warnings, rumors), each with sources.
- **Decision Mirror:** the user places a simulated order with virtual money and picks the checked facts behind it. Mirror checks the reasons, tags biases, and holds the order when key facts lack evidence or the position is too large.
- **Learning from mistakes:** a short lesson and quiz for the gap Mirror found; repeats are detected on later orders and tracked in the Journey.

It never gives buy or sell recommendations and never uses real money.

Built for **MoMo Tech Contest 2026** (topics: AI Assistant and Anti-Fraud). This is an independent project, not a MoMo product.

## Status

| Part | State |
| --- | --- |
| Specs and architecture | Done, in [`docs/`](docs/) |
| Clickable prototype | Done, in [`prototype/`](prototype/) |
| Product code | In progress: repository layout in place, skeletons next. The build follows [`docs/CHECKLIST.md`](docs/CHECKLIST.md) |

## Repository

| Path | Content |
| --- | --- |
| [`docs/SPEC-en.md`](docs/SPEC-en.md) | Scope, contracts, rules and acceptance criteria (canonical) |
| [`docs/SPEC-vi.md`](docs/SPEC-vi.md) | Vietnamese translation of the spec |
| [`docs/features/`](docs/features/) | One spec per feature (M1–M9, S1, S2) |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Stack, pipeline, providers, data model, API, operations |
| [`docs/CHECKLIST.md`](docs/CHECKLIST.md) | Ordered build steps from setup to submission |
| [`prototype/`](prototype/) | Static HTML/JS prototype of every Must flow (mock data, no AI) |
| [`AGENTS.md`](AGENTS.md) | Rules and workflow for coding agents and contributors |

Code directories ([ARCHITECTURE §5](docs/ARCHITECTURE.md#5-repository-layout)); most are empty until their checklist item is built:

| Path | Content |
| --- | --- |
| `frontend/` | Next.js app; `src/copy/vi.json` will hold every UI string |
| `backend/app/` | FastAPI app: `api`, `auth`, `verification`, `rules`, `guardrails`, `providers`, `simulator`, `learning`, `journey`, `admin`, `db` |
| `backend/config/`, `backend/content/`, `backend/prompts/` | YAML config, team-written content, versioned prompt templates |
| `backend/seed/`, `backend/scripts/` | Account fixtures and sample inputs; seed and pinning scripts |
| `benchmark/` | Accuracy benchmark (M9) |
| `infra/` | Docker Compose, Caddy, deploy and backup scripts |

## Try the prototype

Open `prototype/index.html` in a browser; no install needed. Log in as `judge1` (seeded journey), `newuser` (first-run flow) or `admin` (kill switch, usage). Any password works. See [`prototype/README.md`](prototype/README.md) for things to try and the trial-use questions.

## Tech stack

| Area | Choice |
| --- | --- |
| Frontend | Next.js (static export), TypeScript, Tailwind, shadcn/ui; AWS Amplify Hosting |
| Backend | FastAPI (Python 3.12), SQLAlchemy 2, Alembic, PostgreSQL 16; Docker Compose on Amazon Lightsail, Caddy |
| AI | Fixed `asyncio` verification pipeline; LLM credit pools (Amazon Bedrock, Google AI Studio) behind one interface; verdicts decided by code |
| Search and reading | Tavily, then AgentCore Web Search; `httpx` + `trafilatura`, `pypdf`, Playwright for JavaScript-only pages |
| Prices | End-of-day reference prices, with a labelled simulated fallback |

Details and reasons: [ARCHITECTURE §2](docs/ARCHITECTURE.md#2-technology-decisions).

## Development

Read [`AGENTS.md`](AGENTS.md) first. In short:

1. Take the next item in [`docs/CHECKLIST.md`](docs/CHECKLIST.md) and read the spec it links to.
2. Build only that item, with tests; tick it in the checklist.
3. Keep the product rules: verdicts and holds in code, verbatim excerpts, no investment advice, credits only, Vietnamese UI strings from the copy file.

Setup and run commands will be added here when the backend and frontend skeletons exist (checklist phase 3).

## For judges (filled in before submission)

The submitted README must cover the points below (SPEC §8). They are placeholders until the product is built.

- **How to run it:** local setup and the live link.
- **Technology:** frameworks, pre-existing assets and open-source libraries used.
- **AI tools:** LLM providers and models, the search API, and the source domain list.
- **Data sources:** price and news sources, and the legal basis for using them.
- **Operations-only switches:** kill switch, limits and provider toggles, which change only in environment variables or the database after submission.
- **Accuracy:** the benchmark score with per-class recall, the confusion matrix and the failure cases.
