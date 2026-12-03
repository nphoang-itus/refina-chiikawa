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

The SQLite file defaults to `backend/refina.db`; set `REFINA_DB_PATH` to use
another path.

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

## Deployment and operations

Production runs on one Amazon Lightsail instance (Ubuntu, 2 GB RAM, 2 GB swap,
Docker with Compose) with two containers: `caddy` (HTTPS) and `app` (FastAPI and
the built frontend, SQLite in the `app_data` volume). See
[ARCHITECTURE §10](docs/ARCHITECTURE.md#10-deployment). Commands below use
`<host>` for the public host name (currently `refina-chiikawa.duckdns.org`) and
`<server>` for the SSH target (`ubuntu@<static-ip>`).

### First setup on the server

1. Create a bare repository the laptop can push to, and a working copy:

   ```sh
   git init --bare ~/refina.git
   git -C ~/refina.git symbolic-ref HEAD refs/heads/main
   ```

2. From the laptop, push the branch to deploy, then clone it on the server:

   ```sh
   git push <server>:refina.git <branch>:refs/heads/main
   ssh <server> 'git clone ~/refina.git ~/refina'
   ```

3. Create `infra/.env` from `infra/.env.example`, fill in the values, and keep it
   private with `chmod 600 infra/.env`. Never commit it or paste its values.
   `SITE_ADDRESS` is the public host name and `REFINA_PUBLIC_ORIGIN` is
   `https://` plus that name. To move to another name, change both, put the old
   one in `LEGACY_SITE_ADDRESS`, and add
   `https://<host>/api/auth/google/callback` to the Google OAuth client.
4. Start the stack in `infra/` with `docker compose up -d --build`. Caddy obtains
   the certificate at the first start.

### Deploy

```sh
git push <server>:refina.git <branch>:refs/heads/main   # on the laptop
ssh <server>
cd ~/refina && git pull && cd infra && docker compose up -d --build
curl -s https://<host>/healthz                            # {"status":"ok","db":"ok"}
```

Run `scripts/check.sh` before every push. The build takes a few minutes on the
2 GB instance; the running container keeps serving during the build and is
replaced in a few seconds after it. A review that is running during the restart
ends as a structured failure.

### Roll back

Return the working copy to the last good commit and rebuild. Data in the volumes
is kept.

```sh
cd ~/refina && git log --oneline -5
git checkout <good-commit> && cd infra && docker compose up -d --build
```

Return to the branch with `git checkout main && git pull` before the next deploy.

### Kill switch, usage and accounts

Run these in `~/refina/infra`:

| Purpose | Command |
| --- | --- |
| Stop all paid provider calls at once | `docker compose exec app python -m app.ops kill-switch on` |
| Allow them again | `docker compose exec app python -m app.ops kill-switch off` |
| Current state | `docker compose exec app python -m app.ops kill-switch status` |
| Today's reserved and settled usage per provider | `docker compose exec app python -m app.ops usage` |
| Delete every account and its data when the demo ends (F8) | `docker compose exec app python -m app.ops accounts purge` |

With the kill switch on, checks and AI features answer with their unavailable
state; fictional lessons, quizzes and real events keep working.

### Logs and health

| Purpose | Command |
| --- | --- |
| Follow app logs (JSON lines) | `docker compose logs -f app` |
| Recent app logs | `docker compose logs --since 30m app` |
| Proxy and certificate logs | `docker compose logs --since 30m caddy` |
| Container state | `docker compose ps` |
| Health from anywhere | `curl -s https://<host>/healthz` |

Logs rotate at 10 MB, three files per container. They never contain pasted text,
reasons, keys or raw IP addresses (F6).

### Rules

- Never delete the `caddy_data` volume: it holds the certificate, and issuing
  many new ones can hit the certificate authority's rate limits.
- SQLite needs no backup: it holds short-lived snapshots, counters and progress.
- Changing `infra/.env` takes effect after `docker compose up -d app`.
- Budget alerts and the instance status alarm send email to the owner; a Bedrock
  budget at 100 % blocks model calls for the app user automatically.
