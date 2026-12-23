"""Recebimento de fotos: valida, grava o original na quarentena e só então registra foto e tarefa."""

import hashlib
import io
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Annotated
from uuid import UUID, uuid4

import anyio.to_thread
from fastapi import APIRouter, Depends, Request, Response
from fastapi.exceptions import RequestValidationError
from PIL import Image
from pydantic import ValidationError
from python_multipart.exceptions import FormParserError
from python_multipart.multipart import MultipartParser, parse_options_header
from sqlalchemy import Connection, text
from sqlalchemy.exc import DataError
from starlette.requests import ClientDisconnect

from . import errors
from .auth import DeviceIdentity, User, check_device, device_or_user, require_device
from .db import transaction
from .devices import profile_id
from .schemas import CaptureMetadata, Id, PhotoAck, PhotoStatus, utcnow
from .settings import Settings, get_settings
from .shifts import find_shift
from .storage import get_storage

router = APIRouter()

PART_LIMITS = {"metadata": 64 * 1024, "image": 5 * 1024 * 1024}
MAX_BODY = sum(PART_LIMITS.values()) + 4096  # delimitadores e cabeçalhos das partes
MAX_PIXELS = 12_000_000
MAX_SCANS = 100
SANITIZE_VERSION = "v1"
# Entre gravar o objeto e registrar a foto. Muito abaixo de 1 h, quando o janitor o trata como órfão (J-08).
UPLOAD_LIMIT = timedelta(minutes=5)
# Decodificar 12 MP custa cerca de 40 MB. O limite também deixa threads livres para as outras rotas.
WORKERS = anyio.CapacityLimiter(4)


async def limited(request: Request) -> AsyncIterator[bytes]:
    """Conta os bytes recebidos: Content-Length pode faltar ou mentir."""
    received = 0
    try:
        async for chunk in request.stream():
            received += len(chunk)
            if received > MAX_BODY:
                raise errors.too_large()
            yield chunk
    except ClientDisconnect:
        raise errors.invalid_request("Envio interrompido.") from None


async def read_parts(request: Request) -> tuple[bytes, bytes]:
    """Exatamente as partes metadata e image, em memória e com limite por parte."""
    kind, options = parse_options_header(request.headers.get("content-type"))
    boundary = options.get(b"boundary")
    if kind != b"multipart/form-data" or not boundary:
        raise errors.invalid_request("Envie multipart/form-data.")
    declared = request.headers.get("content-length", "")
    if declared.isdecimal() and int(declared) > MAX_BODY:
        raise errors.too_large()

    parts: dict[str, bytearray] = {}
    header, value, name, complete = bytearray(), bytearray(), None, False

    def part_begin():
        nonlocal name
        name = None

    def header_end():
        nonlocal name
        if header.lower() == b"content-disposition":
            found = parse_options_header(bytes(value))[1].get(b"name", b"").decode("latin-1")
            if found not in PART_LIMITS or found in parts or name:
                raise errors.invalid_request("Envie só as partes metadata e image, uma vez cada.")
            name, parts[found] = found, bytearray()
        header.clear()
        value.clear()

    def headers_finished():
        if name is None:
            raise errors.invalid_request("Parte sem nome.")

    def part_data(data, start, end):
        parts[name] += data[start:end]
        if len(parts[name]) > PART_LIMITS[name]:
            raise errors.too_large()

    def end():
        nonlocal complete
        complete = True

    callbacks = {
        "on_part_begin": part_begin,
        "on_header_field": lambda data, start, stop: header.extend(data[start:stop]),
        "on_header_value": lambda data, start, stop: value.extend(data[start:stop]),
        "on_header_end": header_end,
        "on_headers_finished": headers_finished,
        "on_part_data": part_data,
        "on_end": end,
    }
    try:
        parser = MultipartParser(boundary, callbacks)
        async for chunk in limited(request):
            parser.write(chunk)
    except FormParserError:
        raise errors.invalid_request("Multipart ilegível.") from None
    if not complete or len(parts) != len(PART_LIMITS):
        raise errors.invalid_request("Envie as partes metadata e image, completas.")
    return bytes(parts["metadata"]), bytes(parts["image"])


def parse_metadata(raw: bytes) -> CaptureMetadata:
    try:
        return CaptureMetadata.model_validate_json(raw)
    except ValidationError as exc:
        raise RequestValidationError([{**e, "loc": ("metadata", *e["loc"])} for e in exc.errors()]) from None


def check_image(jpeg: bytes, meta: CaptureMetadata) -> None:
    if hashlib.sha256(jpeg).hexdigest() != meta.image.sha256:
        raise errors.invalid_image("A imagem não corresponde ao sha256 informado.")
    if not jpeg.startswith(b"\xff\xd8\xff"):
        raise errors.invalid_image("A imagem não é JPEG.")
    # JPEG progressivo com milhares de varreduras cabe em 5 MiB e ocuparia a CPU por horas.
    if jpeg.count(b"\xff\xda") > MAX_SCANS:
        raise errors.invalid_image()
    try:
        with Image.open(io.BytesIO(jpeg), formats=["JPEG"]) as image:
            # Só o cabeçalho foi lido: as dimensões são conferidas antes de alocar os pixels.
            if image.width * image.height > MAX_PIXELS:
                raise errors.invalid_image("A imagem passa de 12 megapixels.")
            if image.size != (meta.image.width, meta.image.height):
                raise errors.invalid_image("As dimensões não são as informadas.")
            image.load()
    except errors.ApiError:
        raise
    except Exception:  # o decodificador lança tipos variados para arquivo corrompido
        raise errors.invalid_image() from None


def find_duplicate(conn: Connection, device: DeviceIdentity, meta: CaptureMetadata) -> PhotoAck | None:
    """Mesmo aparelho, photo_id e digest: vale o que foi gravado primeiro (ADR-0003 J-05)."""
    row = conn.execute(
        text("SELECT device_id, sha256, processing_state FROM app.photos WHERE id = :p"), {"p": meta.photo_id}
    ).first()
    if row:
        if (row.device_id, bytes(row.sha256).hex()) != (device.device_id, meta.image.sha256):
            raise errors.ApiError(409, "photo_digest_conflict", "O identificador já existe com conteúdo diferente.")
        return PhotoAck(photo_id=meta.photo_id, processing_state=row.processing_state, duplicate=True)
    taken = text("SELECT 1 FROM app.photos WHERE shift_id = :s AND seq = :q")
    if conn.scalar(taken, {"s": meta.shift_id, "q": meta.seq}):
        raise errors.ApiError(409, "photo_seq_conflict", "A sequência já foi usada por outra foto do turno.")
    return None


def check_clock(captured_at: datetime, settings: Settings) -> None:
    now = utcnow()
    oldest = now - timedelta(days=settings.capture_max_past_days)
    if not oldest <= captured_at <= now + timedelta(seconds=settings.capture_max_future_s):
        raise errors.ApiError(422, "capture_out_of_range", "Horário de captura fora do intervalo aceito.")


def save_photo(conn: Connection, device: DeviceIdentity, meta: CaptureMetadata, profile: UUID, key: str) -> bool:
    """Foto e tarefa na mesma transação. False: outra tentativa chegou primeiro."""
    saved = conn.execute(
        text("""
          INSERT INTO app.photos (tenant_id, id, shift_id, device_id, camera_profile_id, seq, captured_at, gps_at,
            capture_point, accuracy_m, heading_deg, heading_accuracy_deg, heading_source, speed_mps, fix_age_ms,
            width, height, sha256, raw_key, raw_expires_at)
          VALUES (:t, :id, :shift, :device, :profile, :seq, :captured_at, :gps_at,
            public.ST_SetSRID(public.ST_MakePoint(:lon, :lat), 4326)::public.geography, :accuracy_m, :heading_deg,
            :heading_accuracy_deg, :heading_source, :speed_mps, :fix_age_ms, :width, :height, :sha, :key,
            now() + interval '23 hours')
          ON CONFLICT DO NOTHING"""),
        {
            **meta.model_dump(exclude={"position", "image"}),
            **meta.position.model_dump(),
            "t": device.tenant_id,
            "id": meta.photo_id,
            "shift": meta.shift_id,
            "device": device.device_id,
            "profile": profile,
            "width": meta.image.width,
            "height": meta.image.height,
            "sha": bytes.fromhex(meta.image.sha256),
            "key": key,
        },
    ).rowcount
    if saved:
        conn.execute(
            text("""INSERT INTO app.jobs (tenant_id, job_type, target_id, input_version)
                    VALUES (:t, 'sanitize', :p, :v)"""),
            {"t": device.tenant_id, "p": meta.photo_id, "v": SANITIZE_VERSION},
        )
    return bool(saved)


def ingest(device: DeviceIdentity, raw_metadata: bytes, jpeg: bytes, settings: Settings) -> PhotoAck:
    """Ordem da ADR-0003 J-06. Nenhuma conexão fica presa durante a decodificação e o envio ao storage."""
    meta = parse_metadata(raw_metadata)
    check_image(jpeg, meta)
    with transaction(device.tenant_id) as conn:
        shift = find_shift(conn, device.device_id, meta.shift_id)
        if not shift:
            raise errors.not_found()
        if duplicate := find_duplicate(conn, device, meta):
            return duplicate
        # Depois da duplicata: foto já aceita continua confirmada mesmo que a repetição chegue tarde.
        check_clock(meta.captured_at, settings)
        profile = profile_id(conn, meta.camera_profile)
        if profile != shift.camera_profile_id:
            raise errors.invalid_request("O perfil de câmera não é o do turno.")

    key, started = f"{device.tenant_id}/{uuid4().hex}", utcnow()
    get_storage().put_raw(key, jpeg)
    try:
        with transaction(device.tenant_id) as conn:
            check_device(conn, device.device_id)  # revogado durante o envio não recebe confirmação
            if utcnow() - started > UPLOAD_LIMIT:
                raise errors.ApiError(503, "unavailable", "Serviço temporariamente indisponível.")
            if save_photo(conn, device, meta, profile, key):
                return PhotoAck(photo_id=meta.photo_id, processing_state="received", duplicate=False)
            # O objeto desta tentativa vira órfão e o janitor o remove.
            return find_duplicate(conn, device, meta)
    except DataError:  # número que cabe no JSON e não na coluna
        raise errors.invalid_request("Valor fora do intervalo aceito.") from None


@router.post("/v1/photos", status_code=202)
async def upload_photo(
    device: Annotated[DeviceIdentity, Depends(require_device)],
    settings: Annotated[Settings, Depends(get_settings)],
    request: Request,
    response: Response,
) -> PhotoAck:
    # O corpo só começa a ser lido aqui, depois da autorização.
    raw_metadata, jpeg = await read_parts(request)
    ack = await anyio.to_thread.run_sync(ingest, device, raw_metadata, jpeg, settings, limiter=WORKERS)
    if ack.duplicate:
        response.status_code = 200
    return ack


@router.get("/v1/photos/{id}/status")
def photo_status(
    caller: Annotated[DeviceIdentity | User, device_or_user("municipal_admin", "reviewer", "auditor")], id: Id
) -> PhotoStatus:
    own = "AND device_id = :d" if isinstance(caller, DeviceIdentity) else ""
    params = {"p": id, "d": caller.device_id} if own else {"p": id}
    with transaction(caller.tenant_id) as conn:
        row = conn.execute(
            text(f"""SELECT id AS photo_id, shift_id, processing_state, privacy_state, privacy_policy_version,
                       error_code FROM app.photos WHERE id = :p {own}"""),  # noqa: S608
            params,
        ).first()
    if not row:
        raise errors.not_found()
    return PhotoStatus.model_validate(row._mapping)
