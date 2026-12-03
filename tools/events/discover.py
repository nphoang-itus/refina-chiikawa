"""Grow the real-event library ahead of time (F10 “Event tool”, step 0).

``run`` looks for events that fill the library's gaps (optionally weighted by the
server's aggregate ``python -m app.ops demand`` output), filters them and keeps
the survivors in ``tools/events/pending/``. Nothing reaches the app until the
owner reads a draft and runs ``approve``.

``run`` spends Tavily and Bedrock credit and is opt-in. It reads the Tavily key
from --tavily-key-file and AWS credentials from the usual environment variables.

From the repository root:
    PYTHONPATH=backend uv run --project backend --locked \
        python -m tools.events.discover run --attempts 10 \
        --tavily-key-file PATH [--demand demand.json]
    ... python -m tools.events.discover list | show ID | approve ID
"""

import argparse
import asyncio
import json
import random
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.parse import urlsplit

import boto3  # type: ignore[import-untyped]
import httpx
import yaml  # type: ignore[import-untyped]
from pydantic import SecretStr

from app.budget import Budget
from app.config import Config, SourceConfig, load_config
from app.db.store import Database
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.topics import load_topics
from app.main import DEFAULT_CONFIG_DIR, DEFAULT_EVENT_DIR, DEFAULT_TOPIC_DIR
from app.practice.events import Company, Event, MarketIndex, Prices, Window, load_event
from app.providers.fetcher import DEFAULT_CA_BUNDLE, SafeFetcher, _ssl_context
from app.providers.search_tavily import SearchUnavailable, Tavily
from app.text.dates import today_vietnam
from app.verification.documents import read_candidate
from app.verification.search import Candidate
from app.verification.validate import Document
from tools.events.check_official import exchange_session
from tools.events.check_sources import event_sources, verify_excerpts
from tools.events.discovery import Discovery, DiscoveryConfig, Rejected, Target
from tools.events.drafts import read_draft, write_draft
from tools.events.fetch_sessions import build_window

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "discover.yaml"
PENDING = HERE / "pending"
HABITS = ("buy_after_rise", "buy_after_fall", "large_share")


def load_discovery_config(path: Path = CONFIG_PATH) -> DiscoveryConfig:
    return DiscoveryConfig.model_validate(yaml.safe_load(path.read_text("utf-8")))


def plan_targets(
    config: DiscoveryConfig,
    app_config: Config,
    library: Sequence[Event],
    demand: dict[str, Any],
    attempts: int,
    today: date,
    rng: random.Random,
) -> list[Target]:
    """Cells (level, habit) that learners are short of first, then the thinnest."""
    levels: Counter[str] = Counter(str(event.level) for event in library)
    tags: Counter[tuple[str, str | None]] = Counter(
        (str(event.level), habit) for event in library for habit in event.habits
    )
    short = demand.get("short", {})
    habits = demand.get("habits", {})
    cells = [(level, habit) for level in config.kinds for habit in (None, *HABITS)]
    rng.shuffle(cells)
    cells.sort(
        key=lambda cell: (
            -short.get(cell[0], 0),
            -habits.get(cell[1], 0),
            levels[cell[0]],
            tags[cell] if cell[1] else levels[cell[0]],
        )
    )
    issuers = [
        source
        for source in app_config.sources.sources
        if source.domain in config.companies and source.entity is not None
    ]
    rng.shuffle(issuers)
    years = range(config.min_decision_date.year, (today - timedelta(days=45)).year + 1)
    targets = []
    for number in range(attempts):
        level, habit = cells[number % len(cells)]
        issuer = issuers[number % len(issuers)]
        assert issuer.entity is not None
        targets.append(
            Target(
                domain=issuer.domain,
                entity=issuer.entity,
                level=level,
                habit=habit,
                kind=rng.choice(config.kinds[level][habit or "any"]),
                year=rng.choice(list(years)),
            )
        )
    return targets


class Limit(RuntimeError):
    """A spending cap of this run was reached."""


class BedrockModel:
    def __init__(self, config: Config, max_calls: int) -> None:
        llm = config.providers.llm
        self.client = boto3.client("bedrock-runtime", region_name=llm.region)
        self.model_id = llm.model_id
        self.price = llm.price_per_million_tokens
        self.max_calls = max_calls
        self.calls = self.input_tokens = self.output_tokens = 0

    def ask(self, system: str, user: str, schema: dict[str, object]) -> dict[str, Any]:
        if self.calls >= self.max_calls:
            raise Limit("model call cap reached")
        self.calls += 1
        response = self.client.converse(
            modelId=self.model_id,
            system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": user[:60_000]}]}],
            inferenceConfig={"maxTokens": 600, "temperature": 0},
            toolConfig={
                "tools": [
                    {
                        "toolSpec": {
                            "name": "answer",
                            "description": "The answer",
                            "inputSchema": {"json": schema},
                        }
                    }
                ],
                "toolChoice": {"tool": {"name": "answer"}},
            },
        )
        self.input_tokens += response["usage"]["inputTokens"]
        self.output_tokens += response["usage"]["outputTokens"]
        for part in response["output"]["message"]["content"]:
            if "toolUse" in part:
                return dict(part["toolUse"]["input"])
        raise Rejected("model: no structured answer")

    def cost_usd(self) -> float:
        return (
            self.input_tokens * float(self.price.input)
            + self.output_tokens * float(self.price.output)
        ) / 1_000_000


def with_press(config: Config, domains: Sequence[str]) -> Config:
    """The tool may also read press; the app's allowlist is not changed."""
    known = {source.domain for source in config.sources.sources}
    press = [
        SourceConfig(
            domain=domain, authority="press", scope="context_only", formats=["html"]
        )
        for domain in domains
        if domain not in known
    ]
    review = config.app.review.model_copy(update={"search_press_context": True})
    return config.model_copy(
        update={
            "sources": config.sources.model_copy(
                update={"sources": [*config.sources.sources, *press]}
            ),
            "app": config.app.model_copy(update={"review": review}),
        }
    )


class WebReader:
    def __init__(
        self,
        config: Config,
        tavily: Tavily,
        fetcher: SafeFetcher,
        *,
        docs_per_search: int,
        max_searches: int,
    ) -> None:
        self.config = config
        self.tavily = tavily
        self.fetcher = fetcher
        self.docs_per_search = docs_per_search
        self.max_searches = max_searches
        self.searches = 0

    async def find(
        self, query: str, domains: frozenset[str], between: tuple[date, date]
    ) -> list[Document]:
        if self.searches >= self.max_searches:
            raise Limit("search cap reached")
        self.searches += 1
        try:
            results = await self.tavily.search(
                query, allowed_domains=domains, published_between=between
            )
        except SearchUnavailable:
            raise Rejected("search: provider failed") from None
        urls = frozenset(result.url for result in results)
        readings = []
        for number, result in enumerate(results[: self.docs_per_search]):
            source = self.config.sources.match_host(urlsplit(result.url).hostname or "")
            if source is None:
                continue
            candidate = Candidate(result, source, datetime.now(UTC))
            readings.append(
                read_candidate(
                    candidate,
                    f"d{self.searches}_{number}",
                    self.fetcher,
                    self.config.app,
                    self.config.sources,
                    urls,
                    self.config.app.timeouts_s.fetch_total,
                )
            )
        return [r.document for r in await asyncio.gather(*readings) if r.document]


class ExchangeMarket:
    def __init__(
        self, client: httpx.AsyncClient, config: Config, window: Window
    ) -> None:
        self.client = client
        self.config = config
        self.shape = window

    async def session_on_or_after(self, company: Company, day: date) -> date | None:
        for offset in range(14):
            candidate = day + timedelta(days=offset)
            if candidate >= today_vietnam():
                break
            if candidate.weekday() >= 5:
                continue
            try:
                found = await exchange_session(
                    self.client, company, candidate, self.config.app
                )
            except (ValueError, httpx.HTTPError):
                raise Rejected("prices: exchange report unreadable") from None
            if found is not None:
                return candidate
        return None

    async def window(
        self, company: Company, decision: date
    ) -> tuple[Prices, MarketIndex | None]:
        try:
            return await build_window(
                self.client, company, decision, self.shape, self.config.app
            )
        except httpx.HTTPError:
            raise Rejected("prices: exchange unreachable") from None


def library_events(config: Config) -> tuple[list[Event], set[str]]:
    topics = set(load_topics(DEFAULT_TOPIC_DIR, config.app.learning))
    rejects = RecommendationFilter(config.filter).rejects
    events = []
    for directory in (DEFAULT_EVENT_DIR, PENDING):
        for path in sorted(directory.glob("event_*.yaml")):
            if not read_draft(path).get("fictional"):
                events.append(load_event(path, topics=topics, rejects=rejects))
    return events, topics


async def _verify(event: Event, config: Config, budget: Budget) -> None:
    hosts = event_sources(event, config.sources)
    await verify_excerpts(
        event, SafeFetcher(config.app, hosts, budget), config.app, hosts
    )


async def run(arguments: argparse.Namespace) -> dict[str, Any]:
    base = load_config(DEFAULT_CONFIG_DIR)
    discovery_config = load_discovery_config()
    config = with_press(base, discovery_config.press_domains)
    demand = json.loads(arguments.demand.read_text("utf-8")) if arguments.demand else {}
    library, _ = library_events(base)
    today = today_vietnam()
    targets = plan_targets(
        discovery_config,
        base,
        library,
        demand,
        arguments.attempts,
        today,
        random.Random(arguments.seed),
    )
    model = BedrockModel(base, arguments.max_model_calls)
    key = SecretStr(arguments.tavily_key_file.expanduser().read_text("utf-8").strip())
    results: list[dict[str, Any]] = []
    PENDING.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="refina-discover-") as directory:
        db = Database(
            Path(directory) / "discover.db",
            base.app.retention,
            base.app.quotas.window_hours,
        )
        try:
            budget = Budget(db, config.providers)
            reader = WebReader(
                config,
                Tavily(
                    config.app,
                    config.providers.search,
                    config.sources,
                    budget,
                    key,
                ),
                SafeFetcher(config.app, config.sources, budget),
                docs_per_search=discovery_config.docs_per_search,
                max_searches=arguments.max_searches,
            )
            async with httpx.AsyncClient(
                verify=_ssl_context(DEFAULT_CA_BUNDLE),
                timeout=httpx.Timeout(base.app.timeouts_s.fetch_total),
                trust_env=False,
                follow_redirects=False,
            ) as client:
                discovery = Discovery(
                    discovery_config,
                    model,
                    reader,
                    ExchangeMarket(
                        client, base, Window.model_validate(discovery_config.window)
                    ),
                    rejects=RecommendationFilter(base.filter).rejects,
                    existing=[(e.company.ticker, e.decision_date) for e in library],
                    today=today,
                )
                for target in targets:
                    label = f"{target.entity.ticker} {target.level} {target.kind}"
                    try:
                        draft = await discovery.attempt(target)
                        event = Event.model_validate(draft)
                        await _verify(event, base, budget)
                        write_draft(PENDING / f"{event.id}.yaml", draft)
                        outcome = f"pending: {event.id}"
                    except Limit as error:
                        results.append({"target": label, "result": str(error)})
                        break
                    except Rejected as error:
                        outcome = str(error)
                    except (ValueError, RuntimeError, httpx.HTTPError) as error:
                        outcome = f"error: {type(error).__name__}: {str(error)[:160]}"
                    results.append({"target": label, "result": outcome})
                    print(f"{label} -> {outcome}", flush=True)
        finally:
            db.close()
    return {
        "attempts": len(results),
        "pending": sum(r["result"].startswith("pending") for r in results),
        "rejected": dict(
            Counter(
                r["result"].split(":")[0]
                for r in results
                if not r["result"].startswith("pending")
            )
        ),
        "searches": reader.searches,
        "model_calls": model.calls,
        "model_cost_usd": round(model.cost_usd(), 4),
        "results": results,
    }


def pending_path(event_id: str) -> Path:
    path = PENDING / f"{Path(event_id).name}.yaml"
    if not path.is_file():
        raise ValueError(f"no pending draft {event_id}")
    return path


def describe(draft: dict[str, Any]) -> str:
    sources = {source["id"]: source for source in draft["sources"]}
    lines = [
        f"{draft['id']}  [{draft['level']}] habits={draft.get('habits')}",
        f"{draft['title']}",
        "{name} ({ticker}), decision {day}".format(
            day=draft["decision_date"], **draft["company"]
        ),
    ]
    for part in ("context", "outcome"):
        lines.append(f"\n{part}:")
        for sentence in draft[part]:
            source = sources[sentence["sources"][0]]
            lines.append(f"- [{source['published_at']}] {sentence['text']}")
            lines.append(f"  {source['url']}")
    return "\n".join(lines)


def approve(event_id: str, target_dir: Path = DEFAULT_EVENT_DIR) -> Path:
    """The owner has read the draft: re-check it and move it into the library."""
    path = pending_path(event_id)
    config = load_config(DEFAULT_CONFIG_DIR)
    topics = set(load_topics(DEFAULT_TOPIC_DIR, config.app.learning))
    event = load_event(
        path, topics=topics, rejects=RecommendationFilter(config.filter).rejects
    )
    destination = target_dir / path.name
    if destination.exists():
        raise ValueError(f"{destination.name} already exists in the library")
    with TemporaryDirectory(prefix="refina-approve-") as directory:
        db = Database(
            Path(directory) / "approve.db",
            config.app.retention,
            config.app.quotas.window_hours,
        )
        try:
            asyncio.run(_verify(event, config, Budget(db, config.providers)))
        finally:
            db.close()
    draft = read_draft(path)
    draft["reviewed"] = True
    write_draft(destination, draft)
    path.unlink()
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    runner = commands.add_parser("run")
    runner.add_argument("--attempts", type=int, default=10)
    runner.add_argument("--max-searches", type=int, default=40)
    runner.add_argument("--max-model-calls", type=int, default=60)
    runner.add_argument("--seed", type=int, default=None)
    runner.add_argument("--demand", type=Path)
    runner.add_argument("--report", type=Path)
    runner.add_argument("--tavily-key-file", type=Path, required=True)
    commands.add_parser("list")
    for name in ("show", "approve"):
        commands.add_parser(name).add_argument("event_id")
    arguments = parser.parse_args()
    try:
        if arguments.command == "run":
            report = asyncio.run(run(arguments))
            if arguments.report:
                arguments.report.write_text(
                    json.dumps(report, ensure_ascii=False, indent=1), "utf-8"
                )
            report.pop("results")
            print(json.dumps(report, ensure_ascii=False))
        elif arguments.command == "list":
            for path in sorted(PENDING.glob("event_*.yaml")):
                draft = read_draft(path)
                print(f"{draft['id']}  [{draft['level']}]  {draft['title']}")
        elif arguments.command == "show":
            print(describe(read_draft(pending_path(arguments.event_id))))
        else:
            print(f"Approved into {approve(arguments.event_id)}")
    except (ValueError, RuntimeError, OSError, yaml.YAMLError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
