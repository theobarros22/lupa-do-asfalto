"""Identidade: quem chama, de que município. Nada disso vem de campo enviado pelo cliente."""

import hashlib
import secrets
from collections.abc import Iterator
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
bearer = HTTPBearer(auto_error=False)


def secret_hash(value: str) -> bytes:
    """Basta SHA-256: os segredos são aleatórios, não senhas escolhidas por pessoa."""
    return hashlib.sha256(value.encode()).digest()


def new_secret() -> str:
    return secrets.token_urlsafe(32)


@dataclass(frozen=True)
class User:
    conn: Connection
    tenant_id: UUID
    user_id: UUID
    role: str
    department_id: UUID | None


@dataclass(frozen=True)
class DeviceIdentity:
    conn: Connection
    tenant_id: UUID
    device_id: UUID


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
            token, key, algorithms=[alg], issuer=issuer, audience=audience, options={"require": required}
        )
        UUID(claims["sub"])
        UUID(claims.get("tid", claims["sub"]))
        return kind, claims
    except jwt.ExpiredSignatureError:
        raise errors.token_expired() from None
    except (jwt.InvalidTokenError, ValueError, TypeError):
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


def require_user(*roles: str):
    """Papéis que podem usar a rota; o papel é conferido antes de qualquer objeto."""

    def dependency(request: Request, decoded: Decoded) -> Iterator[User]:
        kind, claims = decoded
        if kind != "user":
            raise errors.ApiError(403, "wrong_principal", "Credencial de outro tipo.")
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
            refuse_tenant_param(request)
            yield User(conn, row.tenant_id, user_id, row.role, row.department_id)

    return Depends(dependency, scope="function")


def _device(request: Request, decoded: Decoded) -> Iterator[DeviceIdentity]:
    kind, claims = decoded
    if kind != "device":
        raise errors.ApiError(403, "wrong_principal", "Credencial de outro tipo.")
    tenant_id, device_id = UUID(claims["tid"]), UUID(claims["sub"])
    with transaction() as conn:
        set_tenant(conn, tenant_id)
        check_device(conn, device_id)
        refuse_tenant_param(request)
        yield DeviceIdentity(conn, tenant_id, device_id)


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


require_device = Depends(_device, scope="function")
