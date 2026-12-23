"""Cadastro, token, listagem e revogação de aparelhos."""

import base64
import binascii
import json
from datetime import datetime, timedelta
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError

from . import errors
from .audit import audit
from .auth import (
    User,
    check_device,
    issue_device_token,
    new_secret,
    refuse_tenant_param,
    require_user,
    secret_hash,
)
from .db import set_tenant, transaction
from .schemas import (
    Device,
    DeviceEnrollRequest,
    DeviceEnrollResponse,
    DevicePage,
    DeviceRevokeRequest,
    DeviceTokenRequest,
    DeviceTokenResponse,
    EnrollmentCode,
    EnrollmentCodeRequest,
    Id,
    utcnow,
)
from .settings import Settings, get_settings

router = APIRouter()
Admin = Annotated[User, require_user("municipal_admin")]
CODE_TTL = timedelta(minutes=15)

DEVICE_COLUMNS = """SELECT d.id, d.public_id AS device_public_id, p.code AS camera_profile, d.created_at,
  d.last_seen_at, d.revoked_at FROM app.devices d
  LEFT JOIN app.camera_profiles p ON p.tenant_id = d.tenant_id AND p.id = d.camera_profile_id"""


@router.post("/v1/device/enroll", status_code=201, dependencies=[Depends(refuse_tenant_param)])
def enroll_device(body: DeviceEnrollRequest, response: Response) -> DeviceEnrollResponse:
    device_id, public_id, key = uuid4(), f"dev_{uuid4().hex}", new_secret()
    with transaction() as conn:
        try:
            code = conn.execute(
                text("SELECT * FROM app.consume_enrollment_code(:h)"),
                {"h": secret_hash(body.enrollment_code)},
            ).one()
        except DBAPIError as exc:
            if getattr(exc.orig, "sqlstate", None) == "LA002":
                raise errors.credential_invalid() from None
            raise
        set_tenant(conn, code.tenant_id)
        # Quem emitiu precisa continuar administrador: código de pessoa desligada não cadastra aparelho.
        issuer = text("""SELECT 1 FROM app.municipalities t, app.device_enrollment_codes c
                         JOIN app.memberships m ON m.tenant_id = c.tenant_id AND m.user_id = c.created_by
                         WHERE c.id = :c AND t.active AND m.active AND m.role = 'municipal_admin'""")
        if not conn.scalar(issuer, {"c": code.code_id}):
            raise errors.credential_invalid()
        conn.execute(
            text("""INSERT INTO app.devices (tenant_id, id, public_id, key_hash, camera_profile_id)
                    VALUES (:t, :id, :pub, :hash, :profile)"""),
            {
                "t": code.tenant_id,
                "id": device_id,
                "pub": public_id,
                "hash": secret_hash(key),
                "profile": code.camera_profile_id,
            },
        )
        conn.execute(
            text("UPDATE app.device_enrollment_codes SET used_by_device_id = :d WHERE id = :c"),
            {"d": device_id, "c": code.code_id},
        )
        audit(conn, code.tenant_id, "device", device_id, "device.enroll", "device", device_id)
        profile = conn.scalar(text("SELECT code FROM app.camera_profiles WHERE id = :p"), {"p": code.camera_profile_id})
    response.headers["Cache-Control"] = "no-store"
    return DeviceEnrollResponse(device_public_id=public_id, device_key=key, camera_profile=profile)


@router.post("/v1/device/token", dependencies=[Depends(refuse_tenant_param)])
def device_token(
    body: DeviceTokenRequest, response: Response, settings: Annotated[Settings, Depends(get_settings)]
) -> DeviceTokenResponse:
    with transaction() as conn:
        row = conn.execute(
            text("SELECT * FROM app.resolve_device(:p, :h)"),
            {"p": body.device_public_id, "h": secret_hash(body.device_key)},
        ).first()
        if not row:
            raise errors.credential_invalid()
        set_tenant(conn, row.tenant_id)
        check_device(conn, row.device_id)
        conn.execute(text("UPDATE app.devices SET last_seen_at = now() WHERE id = :d"), {"d": row.device_id})
    response.headers["Cache-Control"] = "no-store"
    return DeviceTokenResponse(
        access_token=issue_device_token(settings, row.tenant_id, row.device_id),
        expires_in=settings.device_token_ttl_s,
    )


def encode_cursor(created_at: datetime, item_id: UUID) -> str:
    return base64.urlsafe_b64encode(json.dumps([created_at.isoformat(), str(item_id)]).encode()).decode()


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        created_at, item_id = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
        when = datetime.fromisoformat(created_at)
        if when.tzinfo is None:
            raise ValueError
        return when, UUID(item_id)
    except (binascii.Error, ValueError, TypeError, AttributeError):
        raise errors.invalid_request("Cursor inválido.") from None


@router.get("/v1/devices")
def list_devices(
    user: Admin,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
) -> DevicePage:
    where, params = "", {"n": limit + 1}
    if cursor is not None:
        params["at"], params["id"] = decode_cursor(cursor)
        where = " WHERE (d.created_at, d.id) > (:at, :id)"
    with transaction(user.tenant_id) as conn:
        rows = conn.execute(
            text(f"{DEVICE_COLUMNS}{where} ORDER BY d.created_at, d.id LIMIT :n"),  # noqa: S608
            params,
        ).all()
    page = [Device.model_validate(r._mapping) for r in rows[:limit]]
    more = len(rows) > limit
    return DevicePage(items=page, next_cursor=encode_cursor(page[-1].created_at, page[-1].id) if more else None)


def profile_id(conn: Connection, code: str | None) -> UUID | None:
    if code is None:
        return None
    found = conn.scalar(text("SELECT id FROM app.camera_profiles WHERE code = :c"), {"c": code})
    if found is None:
        raise errors.invalid_request("Perfil de câmera desconhecido.")
    return found


@router.post("/v1/devices/enrollment-codes", status_code=201)
def create_enrollment_code(user: Admin, body: EnrollmentCodeRequest, response: Response) -> EnrollmentCode:
    code_id, code, now = uuid4(), new_secret(), utcnow()
    with transaction(user.tenant_id) as conn:
        conn.execute(
            text("""INSERT INTO app.device_enrollment_codes
                      (tenant_id, id, code_hash, camera_profile_id, created_by, created_at, expires_at)
                    VALUES (:t, :id, :hash, :profile, :by, :now, :exp)"""),
            {
                "t": user.tenant_id,
                "id": code_id,
                "hash": secret_hash(code),
                "profile": profile_id(conn, body.camera_profile),
                "by": user.user_id,
                "now": now,
                "exp": now + CODE_TTL,
            },
        )
        audit(conn, user.tenant_id, "user", user.user_id, "enrollment_code.issue", "enrollment_code", code_id)
    response.headers["Cache-Control"] = "no-store"
    return EnrollmentCode(enrollment_code_id=code_id, enrollment_code=code, expires_at=now + CODE_TTL)


@router.post("/v1/devices/{id}/revoke")
def revoke_device(user: Admin, id: Id, body: DeviceRevokeRequest) -> Device:
    with transaction(user.tenant_id) as conn:
        changed = conn.execute(
            text("UPDATE app.devices SET revoked_at = now() WHERE id = :d AND revoked_at IS NULL"), {"d": id}
        ).rowcount
        row = conn.execute(text(f"{DEVICE_COLUMNS} WHERE d.id = :d"), {"d": id}).first()  # noqa: S608
        if not row:
            raise errors.not_found()
        if changed:
            audit(conn, user.tenant_id, "user", user.user_id, "device.revoke", "device", id, body.reason)
    return Device.model_validate(row._mapping)
