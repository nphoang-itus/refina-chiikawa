from ..config import LlmConfig


class LlmUnavailable(RuntimeError):
    def __init__(self) -> None:
        super().__init__("ai_unavailable")


def _require_eligible(config: LlmConfig) -> None:
    if config.trains_on_input:
        raise LlmUnavailable()
