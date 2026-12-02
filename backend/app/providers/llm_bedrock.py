import asyncio
import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol, cast

import boto3  # type: ignore[import-untyped]
from botocore import UNSIGNED  # type: ignore[import-untyped]
from botocore.config import Config as SdkConfig  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]
from pydantic import BaseModel, Field, ValidationError

from ..budget import Budget, TaskName, TokenUsage
from ..config import AppConfig, LlmConfig, TaskConfig
from ..quotas import QuotaCharge
from ..settings import Settings

TOOL_NAME = "finmirror_result"


class LlmUnavailable(RuntimeError):
    def __init__(self) -> None:
        super().__init__("ai_unavailable")


class LlmInvalidOutput(LlmUnavailable):
    """The provider answered, but no attempt matched the forced tool and schema."""


def _require_eligible(config: LlmConfig) -> None:
    if config.trains_on_input:
        raise LlmUnavailable()


class RuntimeClient(Protocol):
    def converse(self, **payload: object) -> Mapping[str, object]: ...


type ClientFactory = Callable[[float], RuntimeClient]


@dataclass(frozen=True)
class Generation[Model: BaseModel]:
    value: Model
    usage: TokenUsage | None


class LanguageModel(Protocol):
    async def generate[Model: BaseModel](
        self,
        task: TaskName,
        system: str,
        user: str,
        schema: type[Model],
        *,
        reflection_session: str | None = None,
        quota: QuotaCharge | None = None,
    ) -> Generation[Model]: ...


class _Usage(BaseModel):
    inputTokens: int = Field(ge=0, strict=True)
    outputTokens: int = Field(ge=0, strict=True)


class _ToolCall(BaseModel):
    name: str
    input: object


class _Block(BaseModel):
    toolUse: _ToolCall | None = None


class _Message(BaseModel):
    content: list[_Block]


class _Output(BaseModel):
    message: _Message


class _ConverseResponse(BaseModel):
    output: _Output
    stopReason: str


def _usage(response: Mapping[str, object]) -> TokenUsage | None:
    try:
        usage = _Usage.model_validate(response.get("usage"))
    except ValidationError:
        return None
    return TokenUsage(usage.inputTokens, usage.outputTokens)


def _sdk_factory(settings: Settings, config: LlmConfig) -> ClientFactory | None:
    token = settings.aws_bearer_token_bedrock
    access_key = settings.aws_access_key_id
    secret_key = settings.aws_secret_access_key
    bearer = token.get_secret_value() if token is not None else ""
    access = access_key.get_secret_value() if access_key is not None else ""
    secret = secret_key.get_secret_value() if secret_key is not None else ""
    if not bearer and not (access and secret):
        return None

    def create(timeout: float) -> RuntimeClient:
        signature = UNSIGNED if bearer else "v4"
        sdk_config = SdkConfig(
            signature_version=signature,
            connect_timeout=timeout,
            read_timeout=timeout,
            retries={"total_max_attempts": 1, "mode": "standard"},
            ignore_configured_endpoint_urls=True,
            proxies={},
        )
        options: dict[str, object] = {}
        if not bearer:
            options["aws_access_key_id"] = access
            options["aws_secret_access_key"] = secret
        client = boto3.session.Session().client(
            "bedrock-runtime",
            region_name=config.region,
            config=sdk_config,
            verify=True,
            **options,
        )
        if bearer:

            def apply_token(request: object, **_kwargs: object) -> None:
                from botocore.awsrequest import AWSPreparedRequest  # type: ignore[import-untyped]

                prepared = cast(AWSPreparedRequest, request)
                prepared.headers["Authorization"] = f"Bearer {bearer}"

            client.meta.events.register_first(
                "before-send.bedrock-runtime.Converse", apply_token
            )
        return cast(RuntimeClient, client)

    return create


def converse_payload(
    config: LlmConfig, task: TaskName, system: str, user: str, schema: type[BaseModel]
) -> dict[str, object]:
    task_config = cast(TaskConfig, getattr(config.tasks, task))
    tool = {
        "toolSpec": {
            "name": TOOL_NAME,
            "description": "Return the structured output.",
            "inputSchema": {"json": schema.model_json_schema()},
        },
    }
    payload: dict[str, object] = {
        "modelId": config.model_id,
        "system": [{"text": system}],
        "messages": [{"role": "user", "content": [{"text": user}]}],
        "toolConfig": {
            "tools": [tool],
            "toolChoice": {"tool": {"name": TOOL_NAME}},
        },
        "inferenceConfig": {"maxTokens": task_config.max_output_tokens},
    }
    if task_config.reasoning == "low":
        payload["additionalModelRequestFields"] = {
            "reasoningConfig": {"type": "enabled", "maxReasoningEffort": "low"},
        }
    return payload


def converse_size(payload: dict[str, object]) -> int:
    return len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode())


class Bedrock:
    def __init__(
        self,
        app_config: AppConfig,
        config: LlmConfig,
        budget: Budget,
        client_factory: ClientFactory | None,
    ) -> None:
        self.app = app_config
        self.config = config
        self.budget = budget
        self.client_factory = client_factory

    @classmethod
    def from_settings(
        cls,
        app_config: AppConfig,
        config: LlmConfig,
        budget: Budget,
        settings: Settings,
    ) -> "Bedrock":
        return cls(app_config, config, budget, _sdk_factory(settings, config))

    async def generate[Model: BaseModel](
        self,
        task: TaskName,
        system: str,
        user: str,
        schema: type[Model],
        *,
        reflection_session: str | None = None,
        quota: QuotaCharge | None = None,
    ) -> Generation[Model]:
        _require_eligible(self.config)
        if self.client_factory is None:
            raise LlmUnavailable()
        task_config = cast(TaskConfig, getattr(self.config.tasks, task))
        payload = converse_payload(self.config, task, system, user, schema)
        # Bound the serialized input before dispatch using a conservative byte count.
        size = converse_size(payload)
        if size > task_config.max_input_tokens:
            raise LlmUnavailable()

        timeout = float(getattr(self.app.timeouts_s, task))
        for attempt in range(2):
            if attempt == 0 and reflection_session is not None:
                quota = QuotaCharge(
                    "reflection_session", reflection_session, reflection_session
                )
            response, usage = await self._invoke(
                task, payload, timeout, quota if attempt == 0 else None
            )
            try:
                envelope = _ConverseResponse.model_validate(response)
                calls = [
                    block.toolUse
                    for block in envelope.output.message.content
                    if block.toolUse
                ]
                if (
                    envelope.stopReason == "tool_use"
                    and len(calls) == 1
                    and calls[0].name == TOOL_NAME
                ):
                    return Generation(schema.model_validate(calls[0].input), usage)
            except ValidationError:
                continue
        raise LlmInvalidOutput()

    async def _invoke(
        self,
        task: TaskName,
        payload: dict[str, object],
        timeout: float,
        quota: QuotaCharge | None,
    ) -> tuple[Mapping[str, object], TokenUsage | None]:
        factory = self.client_factory
        assert factory is not None
        reservation = await self.budget.reserve("bedrock", task=task, quota=quota)
        usage: TokenUsage | None = None

        def dispatch() -> Mapping[str, object]:
            client = factory(timeout)
            try:
                return client.converse(**payload)
            finally:
                close = getattr(client, "close", None)
                if callable(close):
                    close()

        try:
            async with asyncio.timeout(timeout):
                response = await asyncio.to_thread(dispatch)
            usage = _usage(response)
            return response, usage
        except (TimeoutError, BotoCoreError, ClientError):
            raise LlmUnavailable() from None
        finally:
            await self.budget.settle(reservation, tokens=usage)


class FakeBedrock:
    def __init__(
        self, outputs: Iterable[Mapping[str, object] | LlmUnavailable]
    ) -> None:
        self._outputs = iter(outputs)
        self.calls: list[TaskName] = []

    async def generate[Model: BaseModel](
        self,
        task: TaskName,
        system: str,
        user: str,
        schema: type[Model],
        *,
        reflection_session: str | None = None,
        quota: QuotaCharge | None = None,
    ) -> Generation[Model]:
        self.calls.append(task)
        output = next(self._outputs, None)
        if isinstance(output, LlmUnavailable):
            raise output
        if output is None:
            raise LlmUnavailable()
        try:
            return Generation(schema.model_validate(output), None)
        except ValidationError:
            raise LlmInvalidOutput() from None
