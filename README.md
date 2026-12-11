# refina

refina is a Vietnamese-language web app for practising investment decisions and checking investment messages against primary sources. Practice uses virtual money. Both flows work as a guest, with optional Google sign-in to save learning progress.

[User guide (Vietnamese PDF)](docs/refina-huong-dan-su-dung.pdf) · [Product spec](docs/SPEC-en.md) · [Bản tiếng Việt](docs/SPEC-vi.md) · [Architecture](docs/ARCHITECTURE.md) · [Development and operations](docs/DEVELOPMENT.md)

![refina home screen](docs/img/home.png)

## What you can do

- **Thử trước khi đầu tư.** Work through fictional lessons and reviewed historical events, place a simulated order, then take a quiz and track topic mastery.
- **Kiểm tra thông tin.** Paste a Vietnamese investment message, check up to two claims against allowlisted sources, and review exact excerpts and persuasion signals.

refina provides educational feedback. Buy and sell advice, price targets, and real transactions are outside its scope.

| Practice | Message check |
| --- | --- |
| ![Learning path](docs/img/path.png) | ![Message review report](docs/img/check.png) |

## Tech stack

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python%203.12-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white">
  <img alt="Pydantic" src="https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&amp;logo=pydantic&amp;logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&amp;logo=sqlite&amp;logoColor=white">
  <br>
  <img alt="React" src="https://img.shields.io/badge/React%2019-20232A?style=for-the-badge&amp;logo=react&amp;logoColor=61DAFB">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&amp;logo=typescript&amp;logoColor=white">
  <img alt="Vite" src="https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&amp;logo=vite&amp;logoColor=white">
  <img alt="Tailwind CSS" src="https://img.shields.io/badge/Tailwind%20CSS-06B6D4?style=for-the-badge&amp;logo=tailwindcss&amp;logoColor=white">
  <br>
  <img alt="Amazon Bedrock" src="https://img.shields.io/badge/Amazon%20Bedrock%20·%20Nova%202%20Lite-232F3E?style=for-the-badge&amp;logo=amazonwebservices&amp;logoColor=white">
  <img alt="Tavily" src="https://img.shields.io/badge/Tavily%20Search-1D5BF0?style=for-the-badge">
  <img alt="Google Sign-in" src="https://img.shields.io/badge/Google%20Sign--in-4285F4?style=for-the-badge&amp;logo=google&amp;logoColor=white">
  <img alt="Amazon Lightsail" src="https://img.shields.io/badge/Amazon%20Lightsail-FF9900?style=for-the-badge&amp;logo=amazonwebservices&amp;logoColor=white">
  <br>
  <img alt="Docker" src="https://img.shields.io/badge/Docker%20Compose-2496ED?style=for-the-badge&amp;logo=docker&amp;logoColor=white">
  <img alt="Caddy" src="https://img.shields.io/badge/Caddy-1F88C0?style=for-the-badge&amp;logo=caddy&amp;logoColor=white">
  <img alt="uv" src="https://img.shields.io/badge/uv-DE5FE9?style=for-the-badge&amp;logo=uv&amp;logoColor=white">
  <img alt="pnpm" src="https://img.shields.io/badge/pnpm-F69220?style=for-the-badge&amp;logo=pnpm&amp;logoColor=white">
</p>

### How a message is checked

```mermaid
flowchart LR
    A["Paste a message"] --> B["Extract up to two claims"]
    B --> C["Search allowlisted sources"]
    C --> D["Fetch primary-source text"]
    D --> E["Verify excerpts against that text"]
    E --> F["Show claim results and persuasion signals"]
```

See the [verification specification](docs/features/F4-verification-pipeline.md) for evidence rules.

## Run locally

Install Python 3.12, uv, Node.js 22.13+ in the Node 22 line or Node.js 24+, and pnpm 12.25.1. Run each command from the repository root in its own terminal:

```sh
cd backend && uv sync --locked && uv run --locked uvicorn app.main:create_app --factory --reload
```

```sh
cd frontend && pnpm install --frozen-lockfile && pnpm dev
```

Open the URL printed by Vite. Authored lessons, quizzes, and reviewed events work without provider keys. See the [environment guide](docs/DEVELOPMENT.md#environment-variables) to enable AI and message review. Run `scripts/check.sh` for lint, types, offline tests, and API schema checks.

[Feature specs](docs/features/README.md) · [Credits and disclosures](docs/CREDITS.md)
