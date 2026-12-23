"""Turnos: registro e encerramento, os dois repetíveis pelo aparelho."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy import Connection, Row, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from . import errors
from .auth import DeviceIdentity, require_device
from .db import transaction
from .devices import profile_id
from .schemas import Id, Shift, ShiftCloseRequest, ShiftCreateRequest

router = APIRouter()
Caller = Annotated[DeviceIdentity, Depends(require_device)]


def find_shift(conn: Connection, device_id: UUID, shift_id: UUID) -> Row | None:
    return conn.execute(
        text("""SELECT id AS shift_id, state, started_at, ended_at, camera_profile_id, app_version
                FROM app.shifts WHERE id = :s AND device_id = :d"""),
        {"s": shift_id, "d": device_id},
    ).first()


def answer(row: Row) -> Shift:
    return Shift(shift_id=row.shift_id, state=row.state, started_at=row.started_at, ended_at=row.ended_at)


@router.post("/v1/shifts", status_code=201)
def create_shift(device: Caller, body: ShiftCreateRequest, response: Response) -> Shift:
    with transaction(device.tenant_id) as conn:
        profile = profile_id(conn, body.camera_profile)
        created = conn.execute(
            text("""INSERT INTO app.shifts (tenant_id, id, device_id, camera_profile_id, app_version, started_at)
                    VALUES (:t, :s, :d, :p, :v, :at) ON CONFLICT (tenant_id, id) DO NOTHING"""),
            {
                "t": device.tenant_id,
                "s": body.shift_id,
                "d": device.device_id,
                "p": profile,
                "v": body.app_version,
                "at": body.started_at,
            },
        ).rowcount
        row = find_shift(conn, device.device_id, body.shift_id)
    # Sem linha: o ID já é de outro aparelho do município. A rota não tem 404 no contrato.
    sent = (body.started_at, profile, body.app_version)
    if not row or (row.started_at, row.camera_profile_id, row.app_version) != sent:
        raise errors.ApiError(409, "shift_conflict", "O turno já existe com conteúdo diferente.")
    if not created:
        response.status_code = 200
    return answer(row)


@router.post("/v1/shifts/{id}/close")
def close_shift(device: Caller, id: Id, body: ShiftCloseRequest) -> Shift:
    """Vale o primeiro encerramento: a repetição devolve o estado gravado, sem alterar os contadores."""
    with transaction(device.tenant_id) as conn:
        row = find_shift(conn, device.device_id, id)
        if not row:
            raise errors.not_found()
        if row.state == "open":
            if body.ended_at < row.started_at:
                raise errors.invalid_request("O fim do turno é anterior ao início.")
            conn.execute(
                text("""UPDATE app.shifts SET state = 'closed', ended_at = :at, discard_counts = :counts
                        WHERE id = :s AND state = 'open'""").bindparams(bindparam("counts", type_=JSONB)),
                {"s": id, "at": body.ended_at, "counts": body.discard_counts.model_dump()},
            )
            row = find_shift(conn, device.device_id, id)
    return answer(row)
