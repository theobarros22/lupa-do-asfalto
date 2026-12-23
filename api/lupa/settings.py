from functools import lru_cache
from typing import Annotated

from cryptography.hazmat.primitives.asymmetric.ec import SECP256R1, EllipticCurvePublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from pydantic import Field, SecretStr, StringConstraints, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import make_url
from sqlalchemy.exc import ArgumentError

Filled = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class StorageSettings(BaseSettings):
    """Storage S3 privado. Cada processo recebe só a credencial do seu papel (ADR-0003 J-10)."""

    model_config = SettingsConfigDict(env_prefix="LUPA_", extra="ignore", hide_input_in_errors=True)

    storage_endpoint: str = Field(pattern=r"^https?://")
    storage_region: str = "us-east-1"
    storage_raw_bucket: str = "lupa-quarentena"
    storage_redacted_bucket: str = "lupa-tratado"
    storage_access_key: Filled
    storage_secret_key: SecretStr = Field(min_length=16)

    @field_validator("storage_secret_key", "device_token_secret", check_fields=False)
    @classmethod
    def not_blank(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("segredo em branco")
        return value


class Settings(StorageSettings):
    """Configuração por ambiente (LUPA_*). Sem padrão para segredo: faltou, não sobe."""

    database_url: SecretStr
    device_token_secret: SecretStr = Field(min_length=32)
    device_token_ttl_s: int = Field(default=900, ge=60, le=3600)
    # Chave pública PEM do provedor de identidade. A API nunca tem a chave privada.
    user_jwt_public_key: str
    user_jwt_issuer: Filled
    user_jwt_audience: Filled = "authenticated"

    # Relógio do aparelho em relação ao do servidor (ADR-0003 J-09).
    capture_max_future_s: int = Field(default=300, ge=0)
    capture_max_past_days: int = Field(default=30, ge=1)

    @field_validator("database_url")
    @classmethod
    def postgresql_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("URL de banco inválida") from None  # a mensagem original traz a senha
        if url.get_backend_name() != "postgresql" or not (url.host and url.username and url.database):
            raise ValueError("URL de banco inválida")
        return value

    @field_validator("user_jwt_public_key")
    @classmethod
    def es256_public_key(cls, pem: str) -> str:
        key = load_pem_public_key(pem.encode())
        if not isinstance(key, EllipticCurvePublicKey) or not isinstance(key.curve, SECP256R1):
            raise ValueError("a chave precisa ser pública, EC P-256 (ES256)")
        return pem


@lru_cache
def get_settings() -> Settings:
    return Settings()
