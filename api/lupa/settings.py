from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração por ambiente (LUPA_*). Sem padrão para segredo: faltou, não sobe."""

    model_config = SettingsConfigDict(env_prefix="LUPA_", extra="ignore")

    database_url: SecretStr
    device_token_secret: SecretStr = Field(min_length=32)
    device_token_ttl_s: int = Field(default=900, ge=60, le=3600)
    # Chave pública PEM do provedor de identidade. A API nunca tem a chave privada.
    user_jwt_public_key: str
    user_jwt_issuer: str
    user_jwt_audience: str = "authenticated"


@lru_cache
def get_settings() -> Settings:
    return Settings()
