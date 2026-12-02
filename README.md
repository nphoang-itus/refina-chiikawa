# refina

refina helps Vietnamese-speaking beginners practise an investment decision with
virtual money and examine the public evidence behind a Vietnamese investment message.
The two flows are independent and require no account. Fictional practice scenarios
show possible outcomes and offer an optional AI reflection. Text checks examine up
to two facts against supported primary sources and highlight persuasion signals.

[The canonical product specification](docs/SPEC-en.md) defines the release scope.
The current repository provides the development scaffold.

## Local setup

Install Python 3.12, uv, Node.js 22.13 or later in the Node 22 release line
(or Node.js 24 or later), and pnpm 12.25.1. uv can install the Python runtime with
`uv python install 3.12`.

In one terminal, from the repository root:

```sh
cd backend
uv sync --locked
uv run --locked uvicorn app.main:create_app --factory --reload
```

In another terminal, from the repository root:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open the local URL printed by Vite. Its development server proxies `/api` and
`/healthz` to the FastAPI server on port 8000. The scaffold runs without external
provider credentials.

Existing installations can keep their SQLite file and credentials. Use
`REFINA_DB_PATH` to select an existing database explicitly. Settings prefer the
`REFINA_*` variables when present and still accept the previous variable names.

## Checks and build

From the repository root:

```sh
scripts/check.sh
```

The checks cover backend formatting, lint, types and offline tests, frontend lint,
types and tests, and whether the generated API declarations match FastAPI's
OpenAPI schema. After changing the API, run `pnpm gen:api` from `frontend/` to
refresh those declarations. Run `pnpm build` from `frontend/` to write the
production frontend to `frontend/dist/`.
