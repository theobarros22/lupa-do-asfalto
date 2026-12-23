"""Banco real, dois municípios fictícios, papéis reais. Sem banco, a suíte falha: não pula."""

import os
import secrets
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text

from lupa.bootstrap import LOGINS, bootstrap
from lupa.db import get_engine, set_tenant
from lupa.provision import NewMunicipality, provision
from lupa.schemas import utcnow
from lupa.settings import get_settings

API = Path(__file__).parents[1]
ISSUER = "https://identidade.exemplo.test/auth/v1"
A, B = UUID("aaaaaaaa-0000-4000-8000-00000000000a"), UUID("bbbbbbbb-0000-4000-8000-00000000000b")
ROLES = ("municipal_admin", "reviewer", "field_operator", "auditor")


def user_id(tenant: UUID, role: str) -> UUID:
    return UUID(f"{'a' if tenant == A else 'b'}{ROLES.index(role)}000000-1111-4111-8111-000000000000")


def alembic_config(connection) -> Config:
    config = Config(API / "alembic.ini")
    config.attributes["connection"] = connection
    return config


@pytest.fixture(scope="session")
def server():
    """Cria bancos descartáveis num servidor de teste. LUPA_TEST_ADMIN_URL precisa de superusuário."""
    url = os.environ.get("LUPA_TEST_ADMIN_URL")
    if not url:
        pytest.fail("Defina LUPA_TEST_ADMIN_URL, apontando para um PostgreSQL de teste. Ver README.")
    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    passwords = {name: secrets.token_urlsafe(18) + "%:'\\" for name in ("lupa_migrator", *LOGINS)}
    created = []

    def new_database() -> SimpleNamespace:
        name = f"lupa_test_{uuid4().hex}"
        with admin.connect() as conn:
            conn.exec_driver_sql(f"CREATE DATABASE {name}")
        engines = {"admin": create_engine(make_url(url).set(database=name))}
        with engines["admin"].begin() as conn:
            bootstrap(conn, passwords)
        for login in passwords:
            target = make_url(url).set(username=login, password=passwords[login], database=name)
            engines[login.removeprefix("lupa_").removeprefix("login_")] = create_engine(target)
        db = SimpleNamespace(name=name, **engines)
        created.append((name, engines))
        return db

    yield new_database
    for name, engines in created:
        for engine in engines.values():
            engine.dispose()
        with admin.connect() as conn:
            conn.exec_driver_sql(f"DROP DATABASE {name} WITH (FORCE)")
    admin.dispose()


def upgrade(db, revision="head"):
    with db.migrator.connect() as conn:
        command.upgrade(alembic_config(conn), revision)


def downgrade(db, revision="base"):
    with db.migrator.connect() as conn:
        command.downgrade(alembic_config(conn), revision)


def municipality(tenant: UUID) -> NewMunicipality:
    letter = "A" if tenant == A else "B"
    department = UUID(f"d0000000-0000-4000-8000-0000000000{letter.lower()}1")
    return NewMunicipality(
        id=tenant,
        name=f"Município Sintético {letter}",
        timezone="America/Sao_Paulo",
        departments=[{"id": department, "name": f"Obras {letter}", "type": "obras"}],
        members=[
            {"user_id": user_id(tenant, r), "role": r, "department_id": department if r == "reviewer" else None}
            for r in ROLES
        ],
        camera_profiles=[
            {
                "code": "front-fixed-v1",
                "mounting_height_m": 1.4,
                "pitch_deg": 10,
                "resolution_w": 1920,
                "resolution_h": 1080,
            }
        ],
    )


@pytest.fixture(scope="session")
def db(server):
    db = server()
    upgrade(db)
    for tenant in (A, B):
        with db.provision.begin() as conn:
            provision(conn, municipality(tenant))
    return db


@pytest.fixture(scope="session")
def keys():
    key = ec.generate_private_key(ec.SECP256R1())
    public = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    return SimpleNamespace(private=key, public=public.decode())


@pytest.fixture(scope="session")
def client(db, keys):
    env = {
        "LUPA_DATABASE_URL": db.api.url.render_as_string(hide_password=False),
        "LUPA_DEVICE_TOKEN_SECRET": secrets.token_urlsafe(48),
        "LUPA_USER_JWT_PUBLIC_KEY": keys.public,
        "LUPA_USER_JWT_ISSUER": ISSUER,
    }
    with pytest.MonkeyPatch.context() as patch:
        for name, value in env.items():
            patch.setenv(name, value)
        get_settings.cache_clear()
        get_engine.cache_clear()
        from lupa.main import app

        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client
        get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture(scope="session")
def user_token(keys):
    def make(tenant=A, role="municipal_admin", /, *, key=None, algorithm="ES256", **claims) -> dict:
        payload = {
            "iss": ISSUER,
            "aud": "authenticated",
            "sub": str(user_id(tenant, role)),
            "exp": utcnow() + timedelta(minutes=5),
            "aal": "aal2",
            **claims,
        }
        payload = {k: v for k, v in payload.items() if v is not None}
        signing_key = keys.private if key is None else key or None
        return {"Authorization": f"Bearer {jwt.encode(payload, signing_key, algorithm=algorithm)}"}

    return make


@pytest.fixture
def enroll(client, user_token):
    """Emite código e cadastra um aparelho no município pedido."""

    def run(tenant=A) -> dict:
        issued = client.post(
            "/v1/devices/enrollment-codes",
            json={"camera_profile": "front-fixed-v1"},
            headers=user_token(tenant),
        )
        assert issued.status_code == 201, issued.text
        done = client.post("/v1/device/enroll", json={"enrollment_code": issued.json()["enrollment_code"]})
        assert done.status_code == 201, done.text
        return done.json()

    return run


@pytest.fixture
def as_role(db):
    """Transação de um papel real, com ou sem município; sempre desfeita ao final."""
    open_transactions = []

    def begin(role: str, tenant: UUID | None = None):
        conn = getattr(db, role).connect()
        open_transactions.append((conn, conn.begin()))
        if tenant:
            set_tenant(conn, tenant)
        return conn

    yield begin
    for conn, transaction in open_transactions:
        transaction.rollback()
        conn.close()


def scalar(conn, sql, **params):
    return conn.scalar(text(sql), params)
