import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel

from ..budget import TaskName
from ..config import Config
from ..errors import ApiError
from ..guardrails.recommendation_filter import RecommendationFilter
from ..prompts import Prompt
from ..providers.llm_bedrock import (
    LanguageModel,
    LlmUnavailable,
    converse_payload,
    converse_size,
)
from ..providers.search_tavily import SearchUnavailable
from ..text.dates import today_vietnam
from ..text.normalize import normalize
from .documents import FetchClient, Reading, read_candidate
from .evidence import EvidenceOutput, pack_document_inputs
from .explain import ExplainOutput, check_explanations
from .extract import (
    Claim,
    ExtractOutput,
    OutOfScopeLanguage,
    check_extraction,
)
from .report import Progress, RunResult
from .search import SearchBatch, SearchClient, build_query, choose_candidates, user_urls
from .select_facts import select_facts
from .signals import check_signals
from .validate import EvidenceItem, covers_entity, figure_missing, validate
from .verdict import verdict

type Stage = Literal["analysing", "searching", "reading", "preparing"]
type StageUpdate = Callable[[Stage], Awaitable[None]]
PROMPT_VERSIONS = {"extract": "v2", "evidence": "v1", "explain": "v1"}


def _fact(fact: Claim) -> dict[str, object]:
    return {
        "id": fact.id,
        "text": fact.text,
        "entity": fact.entity,
        "event": fact.event,
        "event_time": fact.event_time,
        "status": fact.status,
        "qualifiers": fact.qualifiers,
    }


def _cut_quote(value: str, limit: int) -> str:
    if len(value) <= limit:
        return value
    prefix = value[:limit]
    return prefix.rsplit(" ", 1)[0] if " " in prefix else prefix


class ReviewPipeline:
    def __init__(
        self,
        config: Config,
        prompts: dict[str, Prompt],
        model: LanguageModel,
        search: SearchClient,
        fetch: FetchClient,
        guard: RecommendationFilter,
    ) -> None:
        self.config = config
        self.prompts = prompts
        self.model = model
        self.search = search
        self.fetch = fetch
        self.guard = guard

    def _render(self, task: TaskName, **data: object) -> str:
        escaped = {
            key: json.dumps(value, ensure_ascii=False)
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            for key, value in data.items()
        }
        return self.prompts[task].render(**escaped)

    async def _generate[Model: BaseModel](
        self, task: TaskName, schema: type[Model], deadline: float, **data: object
    ) -> Model:
        if asyncio.get_running_loop().time() >= deadline:
            raise TimeoutError
        async with asyncio.timeout_at(deadline):
            return (
                await self.model.generate(
                    task, self.prompts[task].system, self._render(task, **data), schema
                )
            ).value

    async def run(
        self, text: str, deadline: float, set_stage: StageUpdate
    ) -> RunResult:
        app = self.config.app
        limits = app.review
        today = today_vietnam().isoformat()
        try:
            output = await self._generate(
                "extract", ExtractOutput, deadline, today=today, text=normalize(text)
            )
            extraction = check_extraction(text, output, limits.max_claims)
        except OutOfScopeLanguage:
            raise ApiError(
                422, "out_of_scope_language", "check.out_of_scope_language"
            ) from None
        except (LlmUnavailable, TimeoutError):
            raise ApiError(503, "busy", "check.busy", reason="ai_unavailable") from None

        claims = tuple(
            replace(
                claim,
                span=_cut_quote(claim.span, limits.excerpt_max_chars),
                text=_cut_quote(
                    claim.span if self.guard.rejects(claim.text) else claim.text,
                    limits.excerpt_max_chars,
                ),
            )
            for claim in extraction.claims
        )
        signals = tuple(
            replace(signal, span=_cut_quote(signal.span, limits.excerpt_max_chars))
            for signal in check_signals(text, extraction.signals, app.signals.max_shown)
        )
        selection = select_facts(claims, limits.max_checked_facts)
        limitations = [*extraction.limitations, *selection.limitations]
        results: dict[str, SearchBatch] = {}
        readings: list[Reading] = []
        evidence: dict[str, tuple[EvidenceItem, ...]] = {}
        duplicates: frozenset[str] = frozenset()
        evidence_ran = False

        if selection.checked:
            await set_stage("searching")
            for fact in selection.checked:
                try:
                    query = build_query(fact, text)
                    if not query:
                        limitations.append("no_relevant_result")
                        continue
                    if asyncio.get_running_loop().time() >= deadline:
                        raise TimeoutError
                    async with asyncio.timeout_at(deadline):
                        domains = frozenset(
                            s.domain
                            for s in self.config.sources.sources
                            if covers_entity(s, fact.entity)
                            or (
                                s.scope == "context_only"
                                and limits.search_press_context
                            )
                        )
                        found = await self.search.search(query, allowed_domains=domains)
                    results[fact.id] = SearchBatch(fact, found, datetime.now(UTC))
                    if not found:
                        limitations.append("no_relevant_result")
                except TimeoutError:
                    limitations.append("timeout")
                    break
                except SearchUnavailable:
                    limitations.append("search_failed")
                except ApiError as exc:
                    if exc.code != "busy":
                        raise
                    limitations.append("budget_reached")
                    break

        candidates = choose_candidates(
            results,
            self.config.sources,
            limits.max_documents,
            include_press=limits.search_press_context,
            input_urls=user_urls(text),
        )
        if results and not candidates:
            limitations.append("no_relevant_result")
        if candidates and "budget_reached" not in limitations:
            await set_stage("reading")
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                limitations.append("timeout")
            else:
                eligible_urls = frozenset(item.result.url for item in candidates)
                readings = list(
                    await asyncio.gather(
                        *(
                            read_candidate(
                                item,
                                f"d{index}",
                                self.fetch,
                                app,
                                self.config.sources,
                                eligible_urls,
                                min(remaining, app.timeouts_s.fetch_total),
                            )
                            for index, item in enumerate(candidates, 1)
                        )
                    )
                )
                limitations.extend(
                    item.limitation for item in readings if item.limitation is not None
                )

        documents = tuple(
            item.document for item in readings if item.document is not None
        )
        checked = tuple(fact for fact in selection.checked if fact.id in results)
        if documents and "budget_reached" not in limitations:
            facts = [_fact(fact) for fact in checked]
            llm_config = self.config.providers.llm
            byte_cap = llm_config.tasks.evidence.max_input_tokens

            def fits(data: list[dict[str, object]]) -> bool:
                user = self._render(
                    "evidence", today=today, facts=facts, documents=data
                )
                return (
                    converse_size(
                        converse_payload(
                            llm_config,
                            "evidence",
                            self.prompts["evidence"].system,
                            user,
                            EvidenceOutput,
                        )
                    )
                    <= byte_cap
                )

            try:
                async with asyncio.timeout_at(deadline):
                    data, offered, truncated = await asyncio.to_thread(
                        pack_document_inputs,
                        documents,
                        checked,
                        limits.sentences_per_document,
                        byte_cap,
                        fits,
                    )
                if truncated:
                    limitations.append("source_truncated")
                if data:
                    evidence_out = await self._generate(
                        "evidence",
                        EvidenceOutput,
                        deadline,
                        today=today,
                        facts=facts,
                        documents=data,
                    )
                    validated = validate(
                        checked,
                        documents,
                        [
                            item
                            for item in evidence_out.judgements
                            if item.doc_id in offered
                            and set(item.sentence_ids).issubset(offered[item.doc_id])
                        ],
                        max_sentence_ids=limits.max_sentence_ids,
                        excerpt_max_chars=limits.excerpt_max_chars,
                    )
                    evidence, duplicates = (
                        validated.evidence,
                        validated.duplicate_doc_ids,
                    )
                evidence_ran = True
            except TimeoutError:
                limitations.append("timeout")
            except LlmUnavailable:
                limitations.append("evidence_failed")
            except ApiError as exc:
                if exc.code != "busy":
                    raise
                limitations.append("budget_reached")

        await set_stage("preparing")
        explanations: dict[str, str] = {}
        if selection.checked and "budget_reached" not in limitations:
            all_verdicts = {
                fact.id: verdict(
                    item.stance
                    for item in evidence.get(fact.id, ())
                    if item.role == "decisive"
                )
                for fact in selection.checked
            }
            # F4 “Explain”: nothing is generated for a Fact the figure rule left
            # without evidence; its fixed explanation says why.
            explained = [
                fact
                for fact in selection.checked
                if not figure_missing(evidence.get(fact.id, ()), all_verdicts[fact.id])
            ]
            verdicts = {fact.id: all_verdicts[fact.id] for fact in explained}
            if explained:
                try:
                    explanation_out = await self._generate(
                        "explain",
                        ExplainOutput,
                        deadline,
                        checked_facts=[
                            {
                                "id": fact.id,
                                "text": fact.text,
                                "verdict": verdicts[fact.id],
                                "excerpts": [
                                    {
                                        "authority": item.authority,
                                        "role": item.role,
                                        "text": item.excerpt,
                                    }
                                    for item in evidence.get(fact.id, ())
                                ],
                            }
                            for fact in explained
                        ],
                    )
                    explanations = check_explanations(
                        explanation_out, verdicts, self.guard
                    )
                except (TimeoutError, LlmUnavailable, ApiError):
                    pass  # Explanation failure has no effect on verdict or coverage.

        return RunResult(
            claims,
            selection.checked,
            evidence,
            explanations,
            signals,
            tuple(item.attempt for item in readings),
            duplicates,
            tuple(limitations),
            Progress(
                len(selection.checked),
                len(results),
                len(candidates),
                len(readings),
                bool(documents),
                evidence_ran,
            ),
        )
