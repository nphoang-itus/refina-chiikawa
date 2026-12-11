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

| Layer | Tools |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python 3.12, FastAPI, Pydantic, SQLite |
| Message review | Amazon Bedrock (Nova 2 Lite), Tavily, allowlisted primary sources |
| Deployment | Docker Compose, Caddy, Amazon Lightsail |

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
