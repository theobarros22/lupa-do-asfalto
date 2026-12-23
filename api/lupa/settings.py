from functools import lru_cache

from cryptography.hazmat.primitives.asymmetric.ec import SECP256R1, EllipticCurvePublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração por ambiente (LUPA_*). Sem padrão para segredo: faltou, não sobe."""

    model_config = SettingsConfigDict(env_prefix="LUPA_", extra="ignore", hide_input_in_errors=True)

    database_url: SecretStr
    device_token_secret: SecretStr = Field(min_length=32)
    device_token_ttl_s: int = Field(default=900, ge=60, le=3600)
    # Chave pública PEM do provedor de identidade. A API nunca tem a chave privada.
    user_jwt_public_key: str
    user_jwt_issuer: str
    user_jwt_audience: str = "authenticated"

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
