# Development and operations

## Environment variables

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
[`infra/.env.example`](../infra/.env.example), with names and no values, is committed.

## Checks and build

```sh
scripts/check.sh
```

This runs backend formatting, lint, types and offline tests (tests never open a
network connection; providers are mocked), frontend lint, types and tests, and
checks that the generated API types match FastAPI's OpenAPI schema. After changing
the API, run `pnpm gen:api` in `frontend/`. `pnpm build` writes the production
frontend to `frontend/dist/`.

## Deploy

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

## Operations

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
