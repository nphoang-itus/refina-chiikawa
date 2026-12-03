# refina

<div align="center">
  <img src="docs/img/home.png" alt="refina home screen" width="100%" />
</div>

<div align="center">

## [Open the live product »](https://refina-chiikawa.duckdns.org)

[User guide (PDF, Vietnamese)](docs/refina-huong-dan-su-dung.pdf) · [Product specification](docs/SPEC-en.md) · [Bản tiếng Việt](docs/SPEC-vi.md) · [Architecture](docs/ARCHITECTURE.md) · [Feature specs](docs/features/README.md)

</div>

refina helps Vietnamese-speaking beginners understand what they believe before they
make an investment decision. It is a desktop-first web app that also works on phones,
and every feature works as a guest. Google sign-in is optional and only keeps
learning progress.

- **Thử trước khi đầu tư** (try before you invest): a learning path of 10 lessons in
  3 stages. Practise a decision with virtual money, first in invented situations, then
  in reviewed real past events where every news sentence cites an exact excerpt and
  prices stop at the decision date. Place a simulated order with lots, price ticks,
  fees, tax and T+2 settlement. Get feedback on your own reason, read a short lesson,
  and take a quiz graded by code that drives per-topic mastery and the next
  suggestion.
- **Kiểm tra thông tin** (check a message): paste a Vietnamese investment message,
  check up to two facts against allowlisted official sources with exact excerpts,
  and see the persuasion signals it uses.

refina never gives buy or sell advice, price targets or safety approvals, and never
handles real money. All companies and people in invented lessons are fictional and
labelled.

## Tech Stack

<div align="center">

| ![Python](https://img.shields.io/badge/Python%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white) | ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white) | ![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white) | ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white) |
|:---:|:---:|:---:|:---:|
| ![React](https://img.shields.io/badge/React%2019-20232A?style=for-the-badge&logo=react&logoColor=61DAFB) | ![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white) | ![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white) | ![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white) |
| ![Amazon Bedrock](https://img.shields.io/badge/Amazon%20Bedrock%20·%20Nova%202%20Lite-232F3E?style=for-the-badge&logo=amazonwebservices&logoColor=white) | ![Tavily](https://img.shields.io/badge/Tavily%20Search-1D5BF0?style=for-the-badge) | ![Google Sign-in](https://img.shields.io/badge/Google%20Sign--in-4285F4?style=for-the-badge&logo=google&logoColor=white) | ![Amazon Lightsail](https://img.shields.io/badge/Amazon%20Lightsail-FF9900?style=for-the-badge&logo=amazonwebservices&logoColor=white) |
| ![Docker](https://img.shields.io/badge/Docker%20Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white) | ![Caddy](https://img.shields.io/badge/Caddy-1F88C0?style=for-the-badge&logo=caddy&logoColor=white) | ![uv](https://img.shields.io/badge/uv-DE5FE9?style=for-the-badge&logo=uv&logoColor=white) | ![pnpm](https://img.shields.io/badge/pnpm-F69220?style=for-the-badge&logo=pnpm&logoColor=white) |

</div>

| Part | Technology |
| --- | --- |
| Backend | Python 3.12, FastAPI with one uvicorn worker, Pydantic v2, server-owned `asyncio` review runs |
| Storage | SQLite (WAL) through the standard `sqlite3` module; lessons, quizzes and reviewed events as YAML in `backend/content/` |
| AI | Amazon Bedrock, Nova 2 Lite, through the `boto3` Converse API with a forced tool call for JSON output |
| Search and sources | Tavily search limited to allowlisted domains; own safe fetcher on `httpx`; `trafilatura` and `lxml` for HTML, `pypdfium2` for PDF |
| Rules in code | Order simulation, fees and tax, quiz grading, mastery, exact-excerpt checks, the advice filter and the spending caps are plain Python, not AI |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS v4, own small components, own SVG price chart, types generated from the OpenAPI schema |
| Sign-in | Google OpenID Connect with PKCE, ID token verified with `PyJWT`; only a keyed hash of the subject is stored |
| Hosting | One Amazon Lightsail instance (`ap-southeast-1`) running Docker Compose: Caddy for HTTPS and one app container |

<div align="center">
  <img src="docs/img/architecture.png" alt="refina architecture" width="100%" />
</div>

More detail: [ARCHITECTURE §2 Technology choices](docs/ARCHITECTURE.md#2-technology-choices).

## Screenshots

<div align="center">

| Learning path | Check a message |
|:---:|:---:|
| <img src="docs/img/path.png" alt="Learning path" width="100%" /> | <img src="docs/img/check.png" alt="Check a message" width="100%" /> |

</div>

## How to run

### Use it online

Open **https://refina-chiikawa.duckdns.org**. No account is needed. To keep learning
progress, choose **Đăng nhập bằng Google** and sign in with your own Google account
through Google's sign-in service. The one-page
[user guide](docs/refina-huong-dan-su-dung.pdf) walks through both flows.

### Run locally

Install Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22.13 or later in the
Node 22 line (or Node.js 24 or later) and pnpm 12.25.1. uv can install Python with
`uv python install 3.12`.

Backend, from the repository root:

```sh
cd backend
uv sync --locked
uv run --locked uvicorn app.main:create_app --factory --reload
```

Frontend, in a second terminal from the repository root:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open the URL printed by Vite. Its development server proxies `/api` and `/healthz`
to FastAPI on port 8000. The SQLite file defaults to `backend/refina.db`; set
`REFINA_DB_PATH` to use another path.

### Environment variables

The backend reads environment variables only; it does not load a `.env` file
locally. Export the ones you need in the backend terminal. Without provider keys
the app still runs: lessons, quizzes and reviewed events work, and the message check
and AI feedback show their "unavailable" state.

| Variable | Needed for |
| --- | --- |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION` | Amazon Bedrock (AI lessons, reason feedback, message check). Region defaults to `ap-southeast-1` |
| `TAVILY_API_KEY` | Source search in the message check |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `REFINA_ACCOUNT_KEY_SECRET` | Optional Google sign-in; all three must be set or sign-in is hidden |
| `REFINA_IP_HASH_SALT` | Keyed hashing of client IPs for rate limits (random value) |
| `REFINA_PUBLIC_ORIGIN`, `SITE_ADDRESS` | Production only: the public origin and Caddy's site address |
| `REFINA_DB_PATH` | Optional SQLite path |

On the server these live in `infra/.env` (mode 600). Only
[`infra/.env.example`](infra/.env.example), with names and no values, is committed.

### Checks and build

```sh
scripts/check.sh
```

This runs backend formatting, lint, types and offline tests (tests never open a
network connection; providers are mocked), frontend lint, types and tests, and
checks that the generated API types match FastAPI's OpenAPI schema. After changing
the API, run `pnpm gen:api` in `frontend/`. `pnpm build` writes the production
frontend to `frontend/dist/`.

### Deploy

Production runs on one Lightsail instance (Ubuntu, 2 GB RAM, 2 GB swap) with two
containers: `caddy` (HTTPS) and `app` (FastAPI and the built frontend, SQLite in the
`app_data` volume). `<server>` is the SSH target and `<host>` the public host name.

First setup on the server:

```sh
git init --bare ~/refina.git
git -C ~/refina.git symbolic-ref HEAD refs/heads/main
# on the laptop: git push <server>:refina.git main:refs/heads/main
git clone ~/refina.git ~/refina
cp ~/refina/infra/.env.example ~/refina/infra/.env && chmod 600 ~/refina/infra/.env   # then fill it in
cd ~/refina/infra && docker compose up -d --build
```

Each deploy:

```sh
git push <server>:refina.git main:refs/heads/main          # on the laptop
ssh <server> 'cd ~/refina && git pull && cd infra && docker compose up -d --build'
curl -s https://<host>/healthz                              # {"status":"ok","db":"ok"}
```

To roll back, `git checkout <good-commit>` in `~/refina` and rebuild; data in the
volumes is kept. Return with `git checkout main && git pull` before the next deploy.

### Operations

Run in `~/refina/infra`:

| Purpose | Command |
| --- | --- |
| Stop all paid provider calls at once | `docker compose exec app python -m app.ops kill-switch on` |
| Allow them again | `docker compose exec app python -m app.ops kill-switch off` |
| Current state | `docker compose exec app python -m app.ops kill-switch status` |
| Today's usage per provider | `docker compose exec app python -m app.ops usage` |
| Delete every account and its data when the demo ends | `docker compose exec app python -m app.ops accounts purge` |
| Follow app logs (JSON lines) | `docker compose logs -f app` |
| Proxy and certificate logs | `docker compose logs --since 30m caddy` |

Logs rotate at 10 MB, three files per container, and never contain pasted text,
reasons, keys or raw IP addresses. Never delete the `caddy_data` volume: it holds
the certificate. Changing `infra/.env` takes effect after `docker compose up -d app`.

## Pre-existing assets

Everything else in the product (code, copy, lessons, quizzes, fictional companies,
UI design) was made for this project.

| Asset | Source | Licence |
| --- | --- | --- |
| Character illustrations (`frontend/src/assets/peeps/`) | [Open Peeps](https://www.openpeeps.com/) by Pablo Stanley | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Be Vietnam Pro font (body text) | [Google Fonts](https://fonts.google.com/specimen/Be+Vietnam+Pro), via `@fontsource/be-vietnam-pro` | SIL OFL 1.1 |
| Bricolage Grotesque font (headings) | [Google Fonts](https://fonts.google.com/specimen/Bricolage+Grotesque), via `@fontsource/bricolage-grotesque` | SIL OFL 1.1 |
| Icons | [Lucide](https://lucide.dev/), via `lucide-react` | ISC |
| Historical prices in reviewed real events | Official daily trading statistics of [HOSE](https://www.hsx.vn) and [HNX](https://www.hnx.vn), cited per event | Public data, cited |
| News excerpts in reviewed real events | Public announcements and press articles, each sentence cited with its URL and exact excerpt in `backend/content/events/` | Short quotations with attribution |

See also [`frontend/src/assets/CREDITS.md`](frontend/src/assets/CREDITS.md).

## Open-source libraries

Versions are the ones locked in `backend/uv.lock` and `frontend/pnpm-lock.yaml`;
licences are read from the installed packages.

**Backend (runtime)**

| Library | Version | Use | Licence |
| --- | --- | --- | --- |
| [FastAPI](https://github.com/fastapi/fastapi) | 0.165.0 | Web API | MIT |
| [Uvicorn](https://github.com/encode/uvicorn) | 0.55.0 | ASGI server | BSD-3-Clause |
| [Pydantic](https://github.com/pydantic/pydantic) | 2.14.4 | Data models and validation | MIT |
| [pydantic-settings](https://github.com/pydantic/pydantic-settings) | 2.16.3 | Environment settings | MIT |
| [boto3](https://github.com/boto/boto3) | 1.44.17 | Amazon Bedrock client | Apache-2.0 |
| [HTTPX](https://github.com/encode/httpx) | 0.29.0 | HTTP client, safe fetcher, Tavily and Google calls | BSD-3-Clause |
| [lxml](https://github.com/lxml/lxml) | 6.2.1 | HTML parsing | BSD-3-Clause |
| [Trafilatura](https://github.com/adbar/trafilatura) | 2.4.0 | Main-text extraction from web pages | Apache-2.0 |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) | 5.15.2 | PDF text extraction | BSD-3-Clause / Apache-2.0 |
| [PyJWT](https://github.com/jpadilla/pyjwt) (with `cryptography`) | 2.15.1 | Google ID token verification | MIT (`cryptography`: Apache-2.0 or BSD-3-Clause) |
| [PyYAML](https://github.com/yaml/pyyaml) | 6.0.4 | Config and content files | MIT |
| [tzdata](https://github.com/python/tzdata) | 2026.6 | Asia/Ho_Chi_Minh time zone | Apache-2.0 |

**Backend (development)**: [pytest](https://github.com/pytest-dev/pytest) 9.2.0 (MIT),
[pytest-socket](https://github.com/miketheman/pytest-socket) 0.8.1 (MIT),
[RESPX](https://github.com/lundberg/respx) 0.23.1 (BSD-3-Clause),
[Ruff](https://github.com/astral-sh/ruff) 0.17.6 (MIT),
[mypy](https://github.com/python/mypy) 2.4.1 (MIT).

**Frontend (runtime)**

| Library | Version | Use | Licence |
| --- | --- | --- | --- |
| [React](https://github.com/facebook/react) and React DOM | 19.3.1 | UI | MIT |
| [lucide-react](https://github.com/lucide-icons/lucide) | 1.85.0 | Icons | ISC |
| [@fontsource/be-vietnam-pro](https://github.com/fontsource/font-files) | 5.3.0 | Self-hosted body font | OFL-1.1 |
| [@fontsource/bricolage-grotesque](https://github.com/fontsource/font-files) | 5.3.0 | Self-hosted heading font | OFL-1.1 |

**Frontend (development)**: [Vite](https://github.com/vitejs/vite) 8.4.0 and
`@vitejs/plugin-react` 6.3.0 (MIT), [Tailwind CSS](https://github.com/tailwindlabs/tailwindcss)
4.3.5 and `@tailwindcss/vite` (MIT), [TypeScript](https://github.com/microsoft/TypeScript)
5.9.3 (Apache-2.0), [ESLint](https://github.com/eslint/eslint) 10.16.0 and
[typescript-eslint](https://github.com/typescript-eslint/typescript-eslint) 8.74.0 (MIT),
[Prettier](https://github.com/prettier/prettier) 3.10.1 (MIT),
[Vitest](https://github.com/vitest-dev/vitest) 4.1.12 (MIT),
[openapi-typescript](https://github.com/openapi-ts/openapi-typescript) 7.13.0 (MIT),
[Playwright](https://github.com/microsoft/playwright) 1.65.1 (Apache-2.0, screenshot
script only).

**Infrastructure**: [Caddy](https://github.com/caddyserver/caddy) (Apache-2.0) as the
HTTPS reverse proxy, [Docker](https://www.docker.com/) with Compose.

## AI tools used

**Inside the product**

| Tool | What it does in refina | What it does not do |
| --- | --- | --- |
| [Amazon Bedrock](https://aws.amazon.com/bedrock/), model **Amazon Nova 2 Lite** | Splits a pasted message into checkable facts, picks evidence sentences from fetched official pages, writes a plain explanation, gives feedback on a typed reason, and writes a lesson from authored notes | It never decides a verdict, a quiz score or an order result, and never creates facts about a real company. Verdict labels are fixed copy; excerpts are checked against the source text by code; an advice filter blocks buy/sell wording. Bedrock does not train on prompts |
| [Tavily](https://tavily.com/) search API | Finds candidate pages, limited to the allowlisted official domains | It is a search service, not a model. Its results are only candidates; the page itself is fetched and read before anything is shown |

AI is only used after the user's consent, under per-session and daily caps, and can
be stopped at once with the kill switch.

**During development**

- [Claude Code](https://claude.com/claude-code) (Anthropic), with the Claude Opus 5.5
  and Claude Sonnet 5.5 models, was used to write and review code, tests and
  documentation. Commits it helped with carry a `Co-Authored-By: Claude` trailer.
  The team reviewed and owns every change; product scope and rules come from the
  documents in [`docs/`](docs/).

## Repository layout

| Path | Contents |
| --- | --- |
| `backend/app/` | FastAPI app, review pipeline, practice and learning logic, providers |
| `backend/config/` | YAML config: quotas, budgets, providers, source allowlist, advice filter |
| `backend/content/` | Authored lessons, quizzes, fictional scenarios and reviewed real events |
| `frontend/src/` | React app; all visible text in `copy/vi.json` |
| `tools/events/` | Offline scripts used to prepare and check real-event content |
| `eval/` | Held-out evaluation cases (internal) |
| `infra/` | Docker Compose, Caddyfile, `.env.example` |
| `docs/` | Specification, feature specs, architecture, checklist, user guide |
