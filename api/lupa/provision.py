"""Criação de município, por comando administrativo e nunca pela API (ADR-0002 G-01).

LUPA_PROVISION_DATABASE_URL=... python -m lupa.provision municipio.json
"""

import json
import os
import sys
from typing import Annotated
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.exc import IntegrityError

from .audit import audit
from .db import set_tenant
from .schemas import Role


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class NewDepartment(Strict):
    id: UUID = Field(default_factory=uuid4)
    name: str
    type: str


class NewMember(Strict):
    user_id: UUID
    role: Role
    department_id: UUID | None = None


class NewProfile(Strict):
    code: str
    orientation: str = "front"
    mounting_height_m: float
    pitch_deg: float
    resolution_w: int
    resolution_h: int


class NewMunicipality(Strict):
    id: UUID = Field(default_factory=uuid4)
    name: str
    timezone: Annotated[str, AfterValidator(lambda name: ZoneInfo(name).key)]
    departments: list[NewDepartment] = []
    members: list[NewMember] = []
    camera_profiles: list[NewProfile] = []


class MembershipConflict(Exception):
    """Mensagem genérica de propósito: não revela vínculo em outro município."""


def provision(conn: Connection, data: NewMunicipality) -> UUID:
    set_tenant(conn, data.id)
    conn.execute(
        text("INSERT INTO app.municipalities (id, name, timezone) VALUES (:id, :name, :timezone)"),
        {"id": data.id, "name": data.name, "timezone": data.timezone},
    )
    for d in data.departments:
        conn.execute(
            text("INSERT INTO app.departments (tenant_id, id, name, type) VALUES (:t, :id, :name, :type)"),
            {"t": data.id, **d.model_dump()},
        )
    for m in data.members:
        try:
            with conn.begin_nested():
                conn.execute(
                    text("""INSERT INTO app.memberships (tenant_id, user_id, role, department_id)
                            VALUES (:t, :user_id, :role, :department_id)"""),
                    {"t": data.id, **m.model_dump()},
                )
        except IntegrityError as exc:
            if getattr(exc.orig, "sqlstate", None) == "23505":
                raise MembershipConflict("Não foi possível vincular este usuário.") from None
            raise
    for p in data.camera_profiles:
        conn.execute(
            text("""INSERT INTO app.camera_profiles (tenant_id, id, code, orientation, mounting_height_m,
                      pitch_deg, resolution_w, resolution_h)
                    VALUES (:t, :id, :code, :orientation, :mounting_height_m, :pitch_deg, :resolution_w,
                      :resolution_h)"""),
            {"t": data.id, "id": uuid4(), **p.model_dump()},
        )
    audit(conn, data.id, "support", "provision", "municipality.create", "municipality", data.id)
    return data.id


def main() -> None:
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        data = NewMunicipality.model_validate(json.load(f))
    engine = create_engine(os.environ["LUPA_PROVISION_DATABASE_URL"], hide_parameters=True)
    with engine.begin() as conn:
        print(provision(conn, data))


if __name__ == "__main__":
    main()
