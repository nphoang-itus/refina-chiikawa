import re
from pathlib import Path
from string import ascii_lowercase, digits
from typing import Annotated, ClassVar, Literal, Self

import yaml  # type: ignore[import-untyped]
from lxml import etree  # type: ignore[import-untyped]
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    PositiveFloat,
    PositiveInt,
    StrictBool,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

from .practice.scenarios import Returns
from .settings import validate_origin

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Origin = Annotated[str, AfterValidator(validate_origin)]
Formats = Annotated[list[Literal["html", "pdf"]], Field(min_length=1)]


class ConfigModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True,
        hide_input_in_errors=True,
        allow_inf_nan=False,
    )


class PracticeConfig(ConfigModel):
    budget_presets: Annotated[list[PositiveInt], Field(min_length=1)]
    budget_default: PositiveInt
    budget_min: PositiveInt
    budget_max: PositiveInt

    @model_validator(mode="after")
    def valid_budgets(self) -> Self:
        if self.budget_default not in self.budget_presets or any(
            not self.budget_min <= value <= self.budget_max
            for value in self.budget_presets
        ):
            raise ValueError(
                "budget presets and default must be within the configured bounds"
            )
        return self


class ReviewConfig(ConfigModel):
    min_chars: PositiveInt
    max_chars: PositiveInt
    max_claims: PositiveInt
    max_checked_facts: Annotated[int, Field(ge=1, le=2)]
    results_per_query: PositiveInt
    max_documents: PositiveInt
    deadline_s: PositiveFloat
    poll_interval_s: PositiveFloat
    poll_give_up_after_deadline_s: PositiveFloat
    capacity_wait_s: PositiveFloat
    sentences_per_document: PositiveInt
    max_sentence_ids: PositiveInt
    excerpt_max_chars: PositiveInt
    search_press_context: bool

    @model_validator(mode="after")
    def valid_limits(self) -> Self:
        if self.min_chars > self.max_chars:
            raise ValueError("min_chars must not exceed max_chars")
        if self.max_checked_facts > self.max_claims:
            raise ValueError("max_checked_facts must not exceed max_claims")
        return self


class TimeoutsConfig(ConfigModel):
    extract: PositiveFloat
    evidence: PositiveFloat
    explain: PositiveFloat
    reflect: PositiveFloat
    lesson: PositiveFloat
    scenario: PositiveFloat
    search: PositiveFloat
    fetch_connect: PositiveFloat
    fetch_total: PositiveFloat
    google: PositiveFloat

    @model_validator(mode="after")
    def valid_fetch_timeouts(self) -> Self:
        if self.fetch_connect > self.fetch_total:
            raise ValueError("fetch_connect must not exceed fetch_total")
        return self


class HtmlConfig(ConfigModel):
    max_bytes: PositiveInt


class SearchTextConfig(ConfigModel):
    min_body_chars: PositiveInt


class PdfConfig(ConfigModel):
    max_pages: PositiveInt
    max_bytes: PositiveInt
    min_valid_char_ratio: Annotated[float, Field(gt=0, le=1)]


class QuotasConfig(ConfigModel):
    window_hours: PositiveInt
    reviews_per_session: PositiveInt
    reflections_per_session: PositiveInt
    lessons_per_subject: PositiveInt
    scenarios_per_subject: PositiveInt
    reviews_per_ip: PositiveInt
    concurrent_reviews: PositiveInt
    running_reviews_per_session: Literal[1]
    signins_per_ip_per_hour: PositiveInt


class SignalsConfig(ConfigModel):
    max_shown: PositiveInt


class RetentionConfig(ConfigModel):
    session_hours: PositiveInt
    usage_days: PositiveInt
    cleanup_batch: PositiveInt


class IdempotencyConfig(ConfigModel):
    pending_grace_s: PositiveFloat


class LessonLimits(ConfigModel):
    min_sections: PositiveInt
    max_sections: PositiveInt
    heading_max_chars: PositiveInt
    body_max_chars: PositiveInt
    personal_max_chars: PositiveInt
    habit_max_chars: PositiveInt

    @model_validator(mode="after")
    def valid_sections(self) -> Self:
        if self.min_sections > self.max_sections:
            raise ValueError("min_sections must not exceed max_sections")
        return self


class OrderLevels(ConfigModel):
    limit: Annotated[list[NonEmpty], Field(min_length=1)]
    full: Annotated[list[NonEmpty], Field(min_length=1)]

    @model_validator(mode="after")
    def progression(self) -> Self:
        if not set(self.limit) < set(self.full):
            raise ValueError("full order topics must extend limit order topics")
        return self


class LargeShareConfig(ConfigModel):
    last: PositiveInt
    min_count: PositiveInt
    min_share: Annotated[float, Field(gt=0, le=1)]


class HabitsConfig(ConfigModel):
    window: PositiveInt
    price_move_pct: PositiveFloat
    min_buys: PositiveInt
    large_share: LargeShareConfig

    @model_validator(mode="after")
    def valid_windows(self) -> Self:
        if (
            self.min_buys > self.window
            or not self.large_share.min_count <= self.large_share.last <= self.window
        ):
            raise ValueError("habit thresholds must fit their observation windows")
        return self


ItemRange = Annotated[
    list[Annotated[int, Field(ge=0)]], Field(min_length=2, max_length=2)
]


class ScenarioLimits(ConfigModel):
    enabled: StrictBool
    title_max_chars: PositiveInt
    setup_items: ItemRange
    evidence_items: ItemRange
    item_max_chars: PositiveInt
    reason_max_chars: PositiveInt
    reflection_max_chars: PositiveInt
    question_max_chars: PositiveInt
    returns: Returns

    @model_validator(mode="after")
    def valid_counts(self) -> Self:
        if self.setup_items[0] < 1 or any(
            low > high for low, high in (self.setup_items, self.evidence_items)
        ):
            raise ValueError("invalid scenario item limits")
        return self

    def prompt_limits(self) -> str:
        entries = self.model_dump(exclude={"returns", "setup_items", "evidence_items"})
        entries.update(
            setup_min=self.setup_items[0],
            setup_max=self.setup_items[1],
            evidence_min=self.evidence_items[0],
            evidence_max=self.evidence_items[1],
        )
        return "\n".join(f"{name}: {value}" for name, value in entries.items())


class LearningConfig(ConfigModel):
    quiz_questions: PositiveInt
    min_questions_per_topic: PositiveInt
    mastery_window: PositiveInt
    mastery_correct_needed: PositiveInt
    lesson: LessonLimits
    order_levels: OrderLevels
    # Concept card id → its order topic (F10 “Concept introductions”).
    concepts: Annotated[dict[NonEmpty, NonEmpty], Field(min_length=1)]
    habits: HabitsConfig
    scenario: ScenarioLimits

    @model_validator(mode="after")
    def valid_mastery(self) -> Self:
        if self.mastery_correct_needed > self.mastery_window:
            raise ValueError("mastery_correct_needed must not exceed mastery_window")
        if self.quiz_questions > self.min_questions_per_topic:
            raise ValueError("quiz_questions must not exceed min_questions_per_topic")
        return self


class AccountsConfig(ConfigModel):
    signed_in_session_days: PositiveInt
    inactive_account_days: PositiveInt
    signin_state_minutes: PositiveInt
    notice_version: PositiveInt
    store_reasons_version: PositiveInt


class ChoiceLeads(ConfigModel):
    """First sentence of a preset-reason reflection, by choice (F2)."""

    wait: NonEmpty
    decline: NonEmpty
    allocate: NonEmpty
    buy: NonEmpty


class AppConfig(ConfigModel):
    origins_dev: list[Origin]
    practice: PracticeConfig
    events: PracticeConfig
    choice_leads: ChoiceLeads
    review: ReviewConfig
    timeouts_s: TimeoutsConfig
    html: HtmlConfig
    search_text: SearchTextConfig
    pdf: PdfConfig
    quotas: QuotasConfig
    signals: SignalsConfig
    retention: RetentionConfig
    idempotency: IdempotencyConfig
    learning: LearningConfig
    accounts: AccountsConfig


class TaskConfig(ConfigModel):
    max_input_tokens: PositiveInt
    max_output_tokens: PositiveInt
    reasoning: Literal["off", "low"]


class TasksConfig(ConfigModel):
    extract: TaskConfig
    evidence: TaskConfig
    explain: TaskConfig
    reflect: TaskConfig
    lesson: TaskConfig
    scenario: TaskConfig


class TokenPrices(ConfigModel):
    input: PositiveFloat
    output: PositiveFloat


class LlmConfig(ConfigModel):
    provider: Literal["bedrock"]
    region: NonEmpty
    trains_on_input: bool
    processing_location: NonEmpty
    model_id: NonEmpty
    price_per_million_tokens: TokenPrices
    daily_cap_usd: PositiveFloat
    tasks: TasksConfig


class SearchConfig(ConfigModel):
    provider: Literal["tavily"]
    depth: Literal["basic"]
    daily_cap_calls: PositiveInt


class ProvidersConfig(ConfigModel):
    llm: LlmConfig
    search: SearchConfig


def _validate_domain(value: str) -> str:
    labels = value.split(".")
    allowed = set(ascii_lowercase + digits + "-")
    if len(labels) < 2 or len(value) > 253 or not labels[-1].isalpha():
        raise ValueError("expected a lowercase DNS domain")
    if any(
        not label
        or len(label) > 63
        or label[0] == "-"
        or label[-1] == "-"
        or not set(label) <= allowed
        for label in labels
    ):
        raise ValueError("expected a lowercase DNS domain")
    return value


class SourceEntity(ConfigModel):
    name: NonEmpty
    aliases: list[NonEmpty]
    ticker: NonEmpty


class EmbeddedHtml(ConfigModel):
    attribute: NonEmpty
    path: list[str | int] = Field(min_length=1)


class SourceConfig(ConfigModel):
    domain: Annotated[str, AfterValidator(_validate_domain)]
    authority: Literal["regulator", "exchange", "depository", "issuer", "press"]
    scope: Literal["market", "issuer", "context_only"]
    formats: Formats
    entity: SourceEntity | None = None
    read_via: Literal["fetch", "search_text"] = "fetch"
    body_start_after: NonEmpty | None = None
    body_end_before: NonEmpty | None = None
    embedded_html: EmbeddedHtml | None = None
    content_xpath: NonEmpty | None = None

    @field_validator("content_xpath")
    @classmethod
    def compiles(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                result = etree.XPath(value)(etree.fromstring("<html><body/></html>"))
            except etree.XPathError:
                raise ValueError("content_xpath is not a valid XPath") from None
            if not isinstance(result, list):
                raise ValueError("content_xpath must select elements")
        return value

    @model_validator(mode="after")
    def valid_source(self) -> Self:
        scope_by_authority = {
            "regulator": "market",
            "exchange": "market",
            "depository": "market",
            "issuer": "issuer",
            "press": "context_only",
        }
        if self.scope != scope_by_authority[self.authority]:
            raise ValueError("the authority does not match the scope")
        if (self.scope == "issuer") != (self.entity is not None):
            raise ValueError("an entity mapping is required only for issuer scope")
        if self.read_via == "search_text":
            if self.body_end_before is None or "html" not in self.formats:
                raise ValueError("search_text requires HTML and an end marker")
        elif self.body_start_after is not None or self.body_end_before is not None:
            raise ValueError("body markers apply only to search_text sources")
        if self.embedded_html and not self.content_xpath:
            raise ValueError("embedded_html requires an article element selector")
        if self.content_xpath is not None and (
            self.read_via != "fetch" or "html" not in self.formats
        ):
            raise ValueError("content_xpath applies only to fetched HTML sources")
        return self


class SourcesConfig(ConfigModel):
    sources: list[SourceConfig]

    @model_validator(mode="after")
    def unique_domains(self) -> Self:
        if len({source.domain for source in self.sources}) != len(self.sources):
            raise ValueError("source domains must be unique")
        return self

    def match_host(self, host: str) -> SourceConfig | None:
        host = host.lower()
        return max(
            (
                source
                for source in self.sources
                if host == source.domain or host.endswith("." + source.domain)
            ),
            key=lambda source: len(source.domain),
            default=None,
        )


Phrases = Annotated[list[NonEmpty], Field(min_length=1)]


class FilterGroups(ConfigModel):
    buy_sell_advice: Phrases
    price_targets: Phrases
    approval_or_safety: Phrases
    person_labels: Phrases


class FilterConfig(ConfigModel):
    groups: FilterGroups
    allowed: list[NonEmpty]


class Config(ConfigModel):
    app: AppConfig
    providers: ProvidersConfig
    sources: SourcesConfig
    filter: FilterConfig


class ConfigError(RuntimeError):
    pass


class _ConfigYamlLoader(yaml.SafeLoader):  # type: ignore[misc]
    # YAML 1.2 keeps reasoning values such as "off" as strings.
    yaml_implicit_resolvers: ClassVar[
        dict[str | None, list[tuple[str, re.Pattern[str]]]]
    ] = {
        first: [
            (tag, pattern)
            for tag, pattern in resolvers
            if tag != "tag:yaml.org,2002:bool"
        ]
        for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }

    def construct_mapping(
        self, node: yaml.MappingNode, deep: bool = False
    ) -> dict[object, object]:
        self.flatten_mapping(node)
        mapping: dict[object, object] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            try:
                duplicate = key in mapping
            except TypeError:
                raise yaml.constructor.ConstructorError(
                    None, None, "invalid mapping key", key_node.start_mark
                ) from None
            if duplicate:
                raise yaml.constructor.ConstructorError(
                    None, None, "duplicate mapping key", key_node.start_mark
                )
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


_ConfigYamlLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|false)$", re.IGNORECASE),
    list("tTfF"),
)


def _load_yaml[Model: BaseModel](path: Path, model: type[Model]) -> Model:
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_ConfigYamlLoader)
    except (OSError, UnicodeError):
        raise ConfigError(f"{path.name}: cannot read configuration file") from None
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        location = (
            ""
            if mark is None
            else f" at line {mark.line + 1}, column {mark.column + 1}"
        )
        raise ConfigError(f"{path.name}: invalid YAML{location}") from None

    try:
        return model.model_validate(data)
    except ValidationError as error:
        problems = []
        for issue in error.errors(
            include_input=False, include_context=False, include_url=False
        ):
            fields = issue["loc"]
            if issue["type"] == "extra_forbidden":
                fields = fields[:-1]
            location = ".".join(map(str, fields)) or "root"
            problems.append(f"{location}: {issue['msg']}")
        raise ConfigError(f"{path.name}: " + "; ".join(problems)) from None


def load_config(directory: Path) -> Config:
    return Config(
        app=_load_yaml(directory / "app.yaml", AppConfig),
        providers=_load_yaml(directory / "providers.yaml", ProvidersConfig),
        sources=_load_yaml(directory / "sources.yaml", SourcesConfig),
        filter=_load_yaml(directory / "filter.yaml", FilterConfig),
    )
