"""Identidade: quem chama, de que município. Nada disso vem de campo enviado pelo cliente."""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Connection, text

from . import errors
from .db import set_tenant, transaction
from .schemas import utcnow
from .settings import Settings, get_settings

DEVICE_ISSUER = "lupa-api"
DEVICE_AUDIENCE = "lupa-device"
CLOCK_SKEW_S = 10
bearer = HTTPBearer(auto_error=False)


def secret_hash(value: str) -> bytes:
    """Basta SHA-256: os segredos são aleatórios, não senhas escolhidas por pessoa."""
    return hashlib.sha256(value.encode()).digest()


def new_secret() -> str:
    return secrets.token_urlsafe(32)


@dataclass(frozen=True)
class DeviceIdentity:
    tenant_id: UUID
    device_id: UUID


@dataclass(frozen=True)
class User:
    tenant_id: UUID
    user_id: UUID
    role: str
    department_id: UUID | None


def issue_device_token(settings: Settings, tenant_id: UUID, device_id: UUID) -> str:
    now = utcnow()
    claims = {
        "iss": DEVICE_ISSUER,
        "aud": DEVICE_AUDIENCE,
        "sub": str(device_id),
        "tid": str(tenant_id),
        "iat": now,
        "exp": now + timedelta(seconds=settings.device_token_ttl_s),
    }
    return jwt.encode(claims, settings.device_token_secret.get_secret_value(), algorithm="HS256")


def _decode(token: str, settings: Settings) -> tuple[str, dict]:
    """Cada algoritmo só vale com a sua chave: HS256 é aparelho, ES256 é pessoa."""
    try:
        alg = jwt.get_unverified_header(token).get("alg")
        if alg == "HS256":
            key, issuer, audience = (
                settings.device_token_secret.get_secret_value(),
                DEVICE_ISSUER,
                DEVICE_AUDIENCE,
            )
            kind, required = "device", ["exp", "sub", "tid"]
        elif alg == "ES256":
            key, issuer, audience = (
                settings.user_jwt_public_key,
                settings.user_jwt_issuer,
                settings.user_jwt_audience,
            )
            kind, required = "user", ["exp", "sub"]
        else:
            raise errors.credential_invalid()
        claims = jwt.decode(
            token,
            key,
            algorithms=[alg],
            issuer=issuer,
            audience=audience,
            leeway=CLOCK_SKEW_S,
            options={"require": required},
        )
        UUID(claims["sub"])
        if kind == "device":
            UUID(claims["tid"])
        return kind, claims
    except jwt.ExpiredSignatureError:
        raise errors.token_expired() from None
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        raise errors.credential_invalid() from None


def _credentials(
    request: Request,
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> tuple[str, dict]:
    if cred is None:
        raise errors.credential_invalid()
    return _decode(cred.credentials, settings)


Decoded = Annotated[tuple[str, dict], Depends(_credentials)]


def refuse_tenant_param(request: Request) -> None:
    if "tenant_id" in request.query_params:
        raise errors.invalid_request("Parâmetro não permitido.")


def wrong_principal():
    return errors.ApiError(403, "wrong_principal", "Credencial de outro tipo.")


def _user(claims: dict, roles: tuple[str, ...]) -> User:
    if claims.get("aal") != "aal2":
        raise errors.ApiError(403, "mfa_required", "Confirme o segundo fator.")
    user_id = UUID(claims["sub"])
    with transaction() as conn:
        row = conn.execute(text("SELECT * FROM app.resolve_membership(:u)"), {"u": user_id}).first()
        if row:
            set_tenant(conn, row.tenant_id)
        if not row or not conn.scalar(text("SELECT active FROM app.municipalities")):
            raise errors.ApiError(403, "no_membership", "Usuário sem vínculo ativo.")
    if row.role not in roles:
        raise errors.ApiError(403, "role_forbidden", "Seu papel não permite esta ação.")
    return User(row.tenant_id, user_id, row.role, row.department_id)


def _device(claims: dict) -> DeviceIdentity:
    device = DeviceIdentity(UUID(claims["tid"]), UUID(claims["sub"]))
    with transaction(device.tenant_id) as conn:
        check_device(conn, device.device_id)
    return device


def require_user(*roles: str):
    """Papéis que podem usar a rota; o papel é conferido antes de qualquer objeto.

    A conexão é devolvida antes de a rota começar. Segurá-la aqui trava a API sob carga: a rota
    espera uma thread que está ocupada esperando conexão. Vale para as três dependências.
    """

    def dependency(request: Request, decoded: Decoded) -> User:
        kind, claims = decoded
        if kind != "user":
            raise wrong_principal()
        user = _user(claims, roles)
        refuse_tenant_param(request)
        return user

    return Depends(dependency)


def require_device(request: Request, decoded: Decoded) -> DeviceIdentity:
    kind, claims = decoded
    if kind != "device":
        raise wrong_principal()
    device = _device(claims)
    refuse_tenant_param(request)
    return device


def device_or_user(*roles: str):
    def dependency(request: Request, decoded: Decoded) -> DeviceIdentity | User:
        kind, claims = decoded
        principal = _device(claims) if kind == "device" else _user(claims, roles)
        refuse_tenant_param(request)
        return principal

    return Depends(dependency)


def check_device(conn: Connection, device_id: UUID) -> None:
    """Revogação vale na requisição seguinte, mesmo com token no prazo (ADR-0002 E-05)."""
    row = conn.execute(
        text("""SELECT d.revoked_at IS NOT NULL AS revoked, m.active FROM app.devices d
                JOIN app.municipalities m ON m.id = d.tenant_id WHERE d.id = :d"""),
        {"d": device_id},
    ).first()
    if not row or not row.active:
        raise errors.credential_invalid()
    if row.revoked:
        raise errors.device_revoked()
