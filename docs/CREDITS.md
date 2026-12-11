# Credits and disclosures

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

See also [`frontend/src/assets/CREDITS.md`](../frontend/src/assets/CREDITS.md).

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
  documents in [project documentation](./).
