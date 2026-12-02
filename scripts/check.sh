#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$repo_root/backend"
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked mypy .
uv run --locked pytest

cd "$repo_root/frontend"
pnpm lint
pnpm typecheck
pnpm test

generated_schema="$(mktemp)"
trap 'rm -f -- "$generated_schema"' EXIT
pnpm gen:api "$generated_schema"
diff -u src/api/schema.d.ts "$generated_schema"
