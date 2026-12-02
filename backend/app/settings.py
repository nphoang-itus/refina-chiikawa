from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import (
    AliasChoices,
    Field,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _default_db_path() -> Path:
    current = BACKEND_DIR / "refina.db"
    legacy = BACKEND_DIR / "finmirror.db"
    return legacy if not current.exists() and legacy.exists() else current


def validate_origin(value: str) -> str:
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        raise ValueError("expected a valid origin") from None
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or value != f"{parts.scheme}://{parts.netloc}"
        or any(character.isspace() for character in value)
    ):
        raise ValueError("expected an HTTP(S) origin without a path or credentials")
    if port == 0 or parts.netloc.endswith(":"):
        raise ValueError("expected a valid origin port")
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(populate_by_name=True, hide_input_in_errors=True)

    environment: Literal["development", "production"] = Field(
        default="development", validation_alias=AliasChoices("REFINA_ENV", "FM_ENV")
    )
    public_origin: str | None = Field(
        default=None,
        validation_alias=AliasChoices("REFINA_PUBLIC_ORIGIN", "FM_PUBLIC_ORIGIN"),
    )
    db_path: Path = Field(
        default_factory=_default_db_path,
        validation_alias=AliasChoices("REFINA_DB_PATH", "FM_DB_PATH"),
    )
    ip_hash_salt: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("REFINA_IP_HASH_SALT", "FM_IP_HASH_SALT"),
    )
    forwarded_allow_ips: str = Field(
        default="",
        validation_alias=AliasChoices(
            "REFINA_FORWARDED_ALLOW_IPS", "FM_FORWARDED_ALLOW_IPS"
        ),
    )
    aws_bearer_token_bedrock: SecretStr | None = None
    aws_access_key_id: SecretStr | None = None
    aws_secret_access_key: SecretStr | None = None
    aws_region: str = "ap-southeast-1"
    tavily_api_key: SecretStr | None = None
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    account_key_secret: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "REFINA_ACCOUNT_KEY_SECRET", "FM_ACCOUNT_KEY_SECRET"
        ),
    )
    site_address: str | None = None

    @property
    def google_configured(self) -> bool:
        return bool(
            self.google_client_id
            and self.google_client_secret
            and self.account_key_secret
        )

    @field_validator("public_origin")
    @classmethod
    def valid_origin(cls, value: str | None) -> str | None:
        return None if value is None else validate_origin(value)

    @model_validator(mode="after")
    def production_requires_https(self) -> Self:
        if self.environment == "production" and (
            self.public_origin is None or not self.public_origin.startswith("https://")
        ):
            raise ValueError("REFINA_PUBLIC_ORIGIN must be HTTPS in production")
        return self


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as error:
        raise RuntimeError(f"Invalid environment settings: {error}") from None
