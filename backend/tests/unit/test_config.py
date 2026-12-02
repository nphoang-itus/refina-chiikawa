import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import settings as settings_module
from app.config import ConfigError, SourcesConfig, load_config
from app.main import DEFAULT_CONFIG_DIR, create_app
from app.settings import Settings, load_settings

VALID_SOURCE = """
sources:
  - domain: example.vn
    authority: regulator
    scope: market
    formats: [html]
    read_via: search_text
    body_end_before: Related articles
"""


def test_default_config_loads() -> None:
    config = load_config(DEFAULT_CONFIG_DIR)
    assert config.app.practice.budget_default in config.app.practice.budget_presets
    assert config.providers.llm.tasks.evidence.reasoning == "off"
    assert any(source.authority == "depository" for source in config.sources.sources)
    assert config.filter.groups.buy_sell_advice
    assert config.filter.allowed
    assert config.app.search_text.min_body_chars == 200


@pytest.mark.parametrize(
    ("filename", "content", "problem"),
    [
        ("app.yaml", "{}", "origins_dev"),
        ("providers.yaml", "llm: [SECRET_SENTINEL", "invalid YAML"),
        ("providers.yaml", "llm: SECRET_SENTINEL", "llm"),
        (
            "sources.yaml",
            VALID_SOURCE.replace("    body_end_before: Related articles", ""),
            "end marker",
        ),
        ("filter.yaml", "groups: {}\ngroups: {}", "invalid YAML"),
        (
            "app.yaml",
            (DEFAULT_CONFIG_DIR / "app.yaml")
            .read_text()
            .replace("max_checked_facts: 2", "max_checked_facts: 3"),
            "max_checked_facts",
        ),
        (
            "providers.yaml",
            (DEFAULT_CONFIG_DIR / "providers.yaml")
            .read_text()
            .replace("daily_cap_usd: 1.5", "daily_cap_usd: .inf"),
            "daily_cap_usd",
        ),
    ],
)
def test_invalid_config_prevents_startup(
    tmp_path: Path, filename: str, content: str, problem: str
) -> None:
    config_dir = tmp_path / "config"
    shutil.copytree(DEFAULT_CONFIG_DIR, config_dir)
    (config_dir / filename).write_text(content, encoding="utf-8")
    db_path = tmp_path / "test.db"
    with (
        pytest.raises(ConfigError, match=filename) as failure,
        TestClient(
            create_app(settings=Settings(db_path=db_path), config_dir=config_dir)
        ),
    ):
        pytest.fail("Invalid configuration allowed startup")
    assert problem in str(failure.value)
    assert "SECRET_SENTINEL" not in str(failure.value)
    assert not db_path.exists()


def test_source_end_marker_is_preserved(tmp_path: Path) -> None:
    config_dir = tmp_path / "config"
    shutil.copytree(DEFAULT_CONFIG_DIR, config_dir)
    (config_dir / "sources.yaml").write_text(VALID_SOURCE, encoding="utf-8")
    (source,) = load_config(config_dir).sources.sources
    assert source.body_end_before == "Related articles"


def test_settings_read_environment_and_redact_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REFINA_ENV", "production")
    monkeypatch.setenv("REFINA_PUBLIC_ORIGIN", "https://example.vn:SECRET_SENTINEL")
    monkeypatch.setenv("TAVILY_API_KEY", "KEY_SENTINEL")
    with pytest.raises(RuntimeError, match="REFINA_PUBLIC_ORIGIN") as failure:
        load_settings()
    assert "SECRET_SENTINEL" not in str(failure.value)
    assert "KEY_SENTINEL" not in str(failure.value)

    monkeypatch.setenv("REFINA_PUBLIC_ORIGIN", "https://example.vn")
    settings = load_settings()
    assert settings.public_origin == "https://example.vn"
    assert settings.tavily_api_key is not None
    assert "KEY_SENTINEL" not in repr(settings)


def test_refina_settings_preserve_existing_db_and_prefer_new_env_names(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(settings_module, "BACKEND_DIR", tmp_path)
    monkeypatch.delenv("REFINA_DB_PATH", raising=False)
    monkeypatch.delenv("FM_DB_PATH", raising=False)
    assert load_settings().db_path == tmp_path / "refina.db"

    previous = tmp_path / "finmirror.db"
    previous.touch()
    assert load_settings().db_path == previous
    assert not (tmp_path / "refina.db").exists()

    updated = tmp_path / "refina-override.db"
    monkeypatch.setenv("FM_DB_PATH", str(previous))
    assert load_settings().db_path == previous
    monkeypatch.setenv("REFINA_DB_PATH", str(updated))
    assert load_settings().db_path == updated


@pytest.mark.parametrize(
    ("extra", "problem"),
    [
        ({"content_xpath": "//div["}, "not a valid XPath"),
        ({"content_xpath": "count(//div)"}, "must select elements"),
        (
            {
                "content_xpath": "//main",
                "read_via": "search_text",
                "body_end_before": "Hết",
            },
            "fetched HTML",
        ),
        ({"content_xpath": "//main", "formats": ["pdf"]}, "fetched HTML"),
    ],
)
def test_invalid_content_xpath_is_rejected(
    extra: dict[str, object], problem: str
) -> None:
    source = {
        "domain": "example-exchange.vn",
        "authority": "exchange",
        "scope": "market",
        "formats": ["html"],
        **extra,
    }
    with pytest.raises(ValidationError, match=problem):
        SourcesConfig.model_validate({"sources": [source]})


def test_review_sentence_id_limit_is_configured() -> None:
    assert load_config(DEFAULT_CONFIG_DIR).app.review.max_sentence_ids == 3
