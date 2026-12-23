"""Modelos das rotas congeladas. A referência é docs/protocols/openapi.yaml; os testes comparam os dois."""

import re
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    field_validator,
)

RFC3339 = re.compile(r"\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d{1,9})?([Zz]|[+-]\d{2}:\d{2})", re.ASCII)
UUID_TEXT = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


def _only(pattern: re.Pattern, kind: type):
    """O pydantic aceita número como data e UUID sem hífen; o contrato, não."""

    def check(value):
        if isinstance(value, kind) or (isinstance(value, str) and pattern.fullmatch(value)):
            return value
        raise ValueError("formato inválido")

    return BeforeValidator(check)


def _to_utc(value: datetime) -> datetime:
    try:
        return value.astimezone(UTC)
    except OverflowError:  # ano 1 ou 9999, com fuso que sai do calendário
        raise ValueError("data fora do calendário") from None


Id = Annotated[UUID, _only(UUID_TEXT, UUID)]
Utc = Annotated[
    AwareDatetime,
    _only(RFC3339, datetime),
    AfterValidator(_to_utc),
    PlainSerializer(lambda v: v.isoformat().replace("+00:00", "Z"), when_used="json"),
]
ProfileCode = Annotated[str, Field(min_length=1, max_length=64)]
Role = Literal["municipal_admin", "reviewer", "field_operator", "auditor"]
ProcessingState = Literal["received", "sanitizing", "sanitized", "detecting", "processed", "privacy_failed", "failed"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    @field_validator("*", mode="after")
    @classmethod
    def no_nul(cls, value):
        """O PostgreSQL não guarda NUL em texto; sem isto a recusa viraria erro interno."""
        if isinstance(value, str) and "\x00" in value:
            raise ValueError("caractere não permitido")
        return value


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- entrada ---


class DeviceEnrollRequest(Input):
    enrollment_code: str = Field(min_length=8, max_length=128)


class DeviceTokenRequest(Input):
    device_public_id: str = Field(min_length=1, max_length=128)
    device_key: str = Field(min_length=1, max_length=128)


class EnrollmentCodeRequest(Input):
    camera_profile: ProfileCode = None  # ausente é permitido; null, não


class DeviceRevokeRequest(Input):
    reason: str = Field(min_length=1, max_length=500)


class ShiftCreateRequest(Input):
    shift_id: Id
    started_at: Utc
    camera_profile: ProfileCode
    app_version: str = Field(min_length=1, max_length=64)


Count = Annotated[int, Field(strict=True, ge=0)]


class DiscardCounts(Input):
    sem_fix: Count
    fix_invalido: Count
    fix_velho: Count
    precisao_baixa: Count
    velocidade_baixa: Count
    qualidade_imagem: Count
    sem_espaco: Count
    camera_indisponivel: Count


class ShiftCloseRequest(Input):
    ended_at: Utc
    discard_counts: DiscardCounts


class CapturePosition(Input):
    lat: float = Field(strict=True, ge=-90, le=90)
    lon: float = Field(strict=True, ge=-180, le=180)
    accuracy_m: float = Field(strict=True, ge=0)


class CaptureImage(Input):
    width: int = Field(strict=True, ge=1)
    height: int = Field(strict=True, ge=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class CaptureMetadata(Input):
    photo_id: Id
    shift_id: Id
    seq: int = Field(strict=True, ge=0)
    captured_at: Utc
    gps_at: Utc
    position: CapturePosition
    speed_mps: float | None = Field(strict=True, ge=0)
    heading_deg: float | None = Field(strict=True, ge=0, lt=360)
    heading_accuracy_deg: float | None = Field(strict=True, default=None, ge=0, le=180)
    heading_source: Literal["gnss", "bussola"] | None = None
    fix_age_ms: int | None = Field(strict=True, default=None, ge=0, le=2000)
    camera_profile: ProfileCode
    image: CaptureImage


# --- saída ---


class DeviceEnrollResponse(Output):
    device_public_id: str
    device_key: str
    camera_profile: str | None


class DeviceTokenResponse(Output):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"  # noqa: S105
    expires_in: int


class EnrollmentCode(Output):
    enrollment_code_id: UUID
    enrollment_code: str
    expires_at: Utc


class Device(Output):
    id: UUID
    device_public_id: str
    camera_profile: str | None
    created_at: Utc
    last_seen_at: Utc | None
    revoked_at: Utc | None


class DevicePage(Output):
    items: list[Device]
    next_cursor: str | None


class Municipality(Output):
    id: UUID
    name: str
    timezone: str


class Me(Output):
    user_id: UUID
    role: Role
    department_id: UUID | None
    municipality: Municipality


class Department(Output):
    id: UUID
    name: str
    type: str


class DepartmentList(Output):
    items: list[Department]


class Health(Output):
    status: Literal["ok"] = "ok"


class PhotoAck(Output):
    photo_id: UUID
    processing_state: ProcessingState
    duplicate: bool


class PhotoStatus(Output):
    photo_id: UUID
    shift_id: UUID
    processing_state: ProcessingState
    privacy_state: Literal["pending", "approved", "failed"]
    privacy_policy_version: str | None
    error_code: Literal["raw_expired", "sanitize_error", "detect_error"] | None


class Shift(Output):
    shift_id: UUID
    state: Literal["open", "closed"]
    started_at: Utc
    ended_at: Utc | None


def utcnow() -> datetime:
    return datetime.now(UTC)
