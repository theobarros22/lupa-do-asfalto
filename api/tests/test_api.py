"""API de ponta a ponta, com banco real e dois municípios."""

import base64
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

from lupa.db import get_engine, set_tenant, transaction
from lupa.main import app
from lupa.schemas import utcnow
from lupa.settings import get_settings

from .conftest import A, B, scalar, user_id
from .test_contract import OPERATIONS, validator

ADMIN_ROUTES = [
    ("GET", "/v1/devices", None),
    ("POST", "/v1/devices/enrollment-codes", {}),
    ("POST", f"/v1/devices/{uuid4()}/revoke", {"reason": "teste"}),
]
USER_ROUTES = [("GET", "/v1/me", None), ("GET", "/v1/departments", None), *ADMIN_ROUTES]


NAIVE_CURSOR = base64.urlsafe_b64encode(json.dumps(["2026-12-07T14:00:00", str(uuid4())]).encode()).decode()


def expect(response, status, code):
    assert response.status_code == status, response.text
    body = response.json()
    assert body["code"] == code
    schema = {401: "Error401", 403: "Error403", 404: "Error404", 422: "Error422"}.get(status, "Error")
    validator(schema).validate(body)
    assert body["request_id"] == response.headers["x-request-id"]
    return body


def conforms(response, method, path, status):
    assert response.status_code == status, response.text
    ref = OPERATIONS[(method, path)]["responses"][str(status)]["content"]["application/json"]["schema"]["$ref"]
    validator(ref.rsplit("/", 1)[1]).validate(response.json())
    return response.json()


def call(client, route, headers=None, **kwargs):
    method, path, body = route
    return client.request(method, path, json=body, headers=headers, **kwargs)


def device_headers(client, device):
    body = {k: device[k] for k in ("device_public_id", "device_key")}
    token = conforms(client.post("/v1/device/token", json=body), "POST", "/v1/device/token", 200)
    return {"Authorization": f"Bearer {token['access_token']}"}


def test_health(client):
    conforms(client.get("/healthz"), "GET", "/healthz", 200)
    conforms(client.get("/readyz"), "GET", "/readyz", 200)


@pytest.mark.parametrize("tenant", [A, B])
@pytest.mark.parametrize("role", ["municipal_admin", "reviewer", "field_operator", "auditor"])
def test_me_and_departments_show_only_own_tenant(client, user_token, tenant, role):
    me = conforms(client.get("/v1/me", headers=user_token(tenant, role)), "GET", "/v1/me", 200)
    assert (me["municipality"]["id"], me["role"]) == (str(tenant), role)
    items = client.get("/v1/departments", headers=user_token(tenant, role)).json()["items"]
    assert [i["name"] for i in items] == [f"Obras {'A' if tenant == A else 'B'}"]


@pytest.mark.parametrize("route", ADMIN_ROUTES, ids=lambda r: r[1].split("/")[-1])
@pytest.mark.parametrize("role", ["reviewer", "field_operator", "auditor"])
def test_only_admin_manages_devices(client, user_token, route, role):
    expect(call(client, route, user_token(A, role)), 403, "role_forbidden")


@pytest.mark.parametrize("route", USER_ROUTES, ids=lambda r: r[1].split("/")[-1])
def test_every_user_route_checks_the_credential(client, user_token, enroll, route):
    expect(call(client, route), 401, "credential_invalid")
    expect(call(client, route, {"Authorization": "Basic eDp5"}), 401, "credential_invalid")
    expect(call(client, route, device_headers(client, enroll())), 403, "wrong_principal")
    expect(call(client, route, user_token(aal="aal1")), 403, "mfa_required")
    expect(call(client, route, user_token(sub=str(uuid4()))), 403, "no_membership")


def test_bad_user_tokens(client, user_token, keys):
    other = ec.generate_private_key(ec.SECP256R1())
    settings = get_settings()
    now = utcnow()
    forged = {"iss": "lupa-api", "aud": "lupa-device", "sub": str(uuid4()), "tid": str(A), "exp": now}
    expect(client.get("/v1/me", headers=user_token(exp=now - timedelta(minutes=1))), 401, "token_expired")
    bad = [
        user_token(key=other),
        user_token(iss="https://outro.exemplo.test"),
        user_token(aud="anon"),
        user_token(exp=None),
        user_token(sub="nao-e-uuid"),
        user_token(sub=None),
        user_token(key="", algorithm="none"),
        # Confusão de algoritmo: a chave pública usada como segredo HMAC.
        {"Authorization": "Bearer " + hmac_with_public_key(keys.public, forged)},
        user_token(key=settings.device_token_secret.get_secret_value(), algorithm="HS512"),
        user_token(key=settings.device_token_secret.get_secret_value(), algorithm="HS256", tid=[1]),
        {"Authorization": "Bearer a.b.c"},
        {"Authorization": "Bearer "},
    ]
    for headers in bad:
        expect(client.get("/v1/me", headers=headers), 401, "credential_invalid")


def hmac_with_public_key(pem: str, claims: dict) -> str:
    """O PyJWT se recusa a assinar assim; monta-se à mão, como faria um atacante."""
    import base64
    import hashlib
    import hmac
    import json

    def part(data: bytes) -> bytes:
        return base64.urlsafe_b64encode(data).rstrip(b"=")

    claims = {**claims, "exp": int(claims["exp"].timestamp()) + 600}
    head = part(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()) + b"." + part(json.dumps(claims).encode())
    return (head + b"." + part(hmac.new(pem.encode(), head, hashlib.sha256).digest())).decode()


def test_tenant_and_role_in_the_token_are_ignored(client, user_token):
    headers = user_token(A, "auditor", tenant_id=str(B), role="municipal_admin", user_metadata={"tenant_id": str(B)})
    me = client.get("/v1/me", headers={**headers, "X-Tenant-Id": str(B)}).json()
    assert (me["municipality"]["id"], me["role"]) == (str(A), "auditor")


def test_tenant_id_from_client_is_refused(client, user_token):
    for route in USER_ROUTES:
        expect(call(client, route, user_token(), params={"tenant_id": str(B)}), 422, "invalid_request")
    expect(
        client.post("/v1/devices/enrollment-codes", json={"tenant_id": str(B)}, headers=user_token()),
        422,
        "invalid_request",
    )
    for path, body in (
        ("/v1/device/enroll", {"enrollment_code": "x" * 10}),
        ("/v1/device/token", {"device_public_id": "x", "device_key": "x"}),
    ):
        expect(client.post(path, params={"tenant_id": "x"}, json=body), 422, "invalid_request")
        expect(client.post(path, json={**body, "tenant_id": "x"}), 422, "invalid_request")


def test_enroll_token_and_revoke(client, db, user_token, enroll):
    device = enroll(A)
    assert device["camera_profile"] == "front-fixed-v1"
    device_headers(client, device)

    listed = client.get("/v1/devices", params={"limit": 200}, headers=user_token(A))
    page = conforms(listed, "GET", "/v1/devices", 200)
    mine = next(d for d in page["items"] if d["device_public_id"] == device["device_public_id"])
    assert mine["last_seen_at"] and mine["revoked_at"] is None
    assert device["device_key"] not in listed.text and "hash" not in listed.text

    # O administrador de B não vê nem revoga; a resposta é igual à de um id que não existe.
    url = f"/v1/devices/{mine['id']}/revoke"
    other = client.get("/v1/devices", params={"limit": 200}, headers=user_token(B)).json()
    assert mine["id"] not in {d["id"] for d in other["items"]}
    seen = expect(client.post(url, json={"reason": "x"}, headers=user_token(B)), 404, "not_found")
    ghost = expect(
        client.post(f"/v1/devices/{uuid4()}/revoke", json={"reason": "x"}, headers=user_token(B)), 404, "not_found"
    )
    assert seen["message"] == ghost["message"]
    device_headers(client, device)  # continua válido

    first = conforms(
        client.post(url, json={"reason": "Extraviado"}, headers=user_token(A)), "POST", "/v1/devices/{id}/revoke", 200
    )
    again = client.post(url, json={"reason": "De novo"}, headers=user_token(A)).json()
    assert first["revoked_at"] and first == again
    with db.api.begin() as conn:
        set_tenant(conn, A)
        event = conn.execute(
            text("SELECT actor_id, reason FROM app.audit_events WHERE action = 'device.revoke' AND object_id = :d"),
            {"d": mine["id"]},
        ).one()  # a repetição não gera segundo evento
    assert tuple(event) == (str(user_id(A, "municipal_admin")), "Extraviado")
    credential = {k: device[k] for k in ("device_public_id", "device_key")}
    expect(client.post("/v1/device/token", json=credential), 401, "device_revoked")


def test_wrong_device_credential(client, enroll):
    device, other = enroll(A), enroll(B)
    for body in (
        {"device_public_id": device["device_public_id"], "device_key": other["device_key"]},
        {"device_public_id": "dev_x", "device_key": device["device_key"]},
    ):
        expect(client.post("/v1/device/token", json=body), 401, "credential_invalid")


def test_enrollment_code_is_single_use(client, user_token):
    issued = client.post("/v1/devices/enrollment-codes", json={}, headers=user_token())
    code = conforms(issued, "POST", "/v1/devices/enrollment-codes", 201)["enrollment_code"]
    assert issued.headers["cache-control"] == "no-store"
    results, barrier = [], threading.Barrier(5)

    def use():
        barrier.wait()
        results.append(client.post("/v1/device/enroll", json={"enrollment_code": code}))

    threads = [threading.Thread(target=use) for _ in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(r.status_code for r in results) == [201, 401, 401, 401, 401]
    used = expect(client.post("/v1/device/enroll", json={"enrollment_code": code}), 401, "credential_invalid")
    unknown = expect(client.post("/v1/device/enroll", json={"enrollment_code": "x" * 43}), 401, "credential_invalid")
    assert used["message"] == unknown["message"]


def test_failed_enrollment_gives_the_code_back(client, user_token, monkeypatch):
    code = client.post("/v1/devices/enrollment-codes", json={}, headers=user_token()).json()["enrollment_code"]
    with monkeypatch.context() as patch:
        patch.setattr("lupa.devices.audit", lambda *a, **k: 1 / 0)
        expect(client.post("/v1/device/enroll", json={"enrollment_code": code}), 500, "unavailable")
    assert client.post("/v1/device/enroll", json={"enrollment_code": code}).status_code == 201


def test_expired_code(client, db, user_token):
    issued = client.post("/v1/devices/enrollment-codes", json={}, headers=user_token()).json()
    with db.admin.begin() as conn:
        conn.execute(
            text("""UPDATE app.device_enrollment_codes SET created_at = now() - interval '20 minutes',
                      expires_at = now() - interval '6 minutes' WHERE id = :i"""),
            {"i": issued["enrollment_code_id"]},
        )
    expect(
        client.post("/v1/device/enroll", json={"enrollment_code": issued["enrollment_code"]}), 401, "credential_invalid"
    )


def test_unknown_profile(client, user_token):
    response = client.post("/v1/devices/enrollment-codes", json={"camera_profile": "nao-existe"}, headers=user_token())
    expect(response, 422, "invalid_request")


def test_inactive_municipality_is_locked_out(client, db, user_token, enroll):
    device = enroll(B)
    credential = {k: device[k] for k in ("device_public_id", "device_key")}

    def set_active(value):
        with db.provision.begin() as conn:
            set_tenant(conn, B)
            conn.execute(text("UPDATE app.municipalities SET active = :v"), {"v": value})

    set_active(False)
    try:
        expect(client.get("/v1/me", headers=user_token(B)), 403, "no_membership")
        expect(client.post("/v1/device/token", json=credential), 401, "credential_invalid")
        assert client.get("/v1/me", headers=user_token(A)).status_code == 200
    finally:
        set_active(True)


def test_inactive_membership_is_no_membership(client, db, user_token):
    who = {"u": user_id(B, "auditor")}
    change = text("UPDATE app.memberships SET active = :v WHERE user_id = :u")

    def set_active(value):
        with db.provision.begin() as conn:
            set_tenant(conn, B)
            assert conn.execute(change, {**who, "v": value}).rowcount == 1

    set_active(False)
    try:
        expect(client.get("/v1/me", headers=user_token(B, "auditor")), 403, "no_membership")
    finally:
        set_active(True)
    assert client.get("/v1/me", headers=user_token(B, "auditor")).status_code == 200


def test_pagination_visits_each_device_once(client, user_token, enroll):
    created = {enroll(A)["device_public_id"] for _ in range(5)}
    seen, cursor = [], None
    while True:
        params = {"limit": 2, **({"cursor": cursor} if cursor else {})}
        page = client.get("/v1/devices", params=params, headers=user_token(A)).json()
        assert len(page["items"]) <= 2
        seen += [d["device_public_id"] for d in page["items"]]
        if len(seen) == 2:
            enroll(A)  # inserção no meio da leitura não repete nem pula
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert len(seen) == len(set(seen)) and created <= set(seen)


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 201},
        {"limit": "x"},
        {"cursor": "%%%"},
        {"cursor": "e30="},
        {"cursor": NAIVE_CURSOR},
        {"cursor": "x" * 513},
    ],
)
def test_bad_page_parameters(client, user_token, params):
    expect(client.get("/v1/devices", params=params, headers=user_token()), 422, "invalid_request")


def test_errors_do_not_echo_input(client, user_token):
    secret = "segredo-que-nao-pode-voltar"
    for body in ({"device_public_id": secret, "device_key": secret, secret: 1}, {"device_key": [secret]}):
        response = client.post("/v1/device/token", json=body)
        assert response.status_code == 422
        assert secret not in response.text
    broken = client.post("/v1/device/token", content=b"{", headers={"Content-Type": "application/json"})
    expect(broken, 422, "invalid_request")
    nul = client.post(f"/v1/devices/{uuid4()}/revoke", json={"reason": "a\x00b"}, headers=user_token())
    expect(nul, 422, "invalid_request")


@pytest.mark.parametrize("body", [b"\xff\xfe", b'{"a":"\xc3"}', b"[" * 100_000, b'{"device_key":' + b"9" * 5000 + b"}"])
def test_unreadable_body_is_422(client, body):
    response = client.post("/v1/device/token", content=body, headers={"Content-Type": "application/json"})
    expect(response, 422, "invalid_request")


def test_many_simultaneous_requests_do_not_starve_the_pool(client, user_token):
    """Regressão: a autorização segurava a conexão enquanto a rota esperava uma thread."""
    headers = user_token()
    with ThreadPoolExecutor(80) as pool:
        codes = list(pool.map(lambda _: client.get("/v1/me", headers=headers).status_code, range(160)))
    assert codes == [200] * 160


def test_commit_happens_before_the_answer(client, user_token, monkeypatch):
    def broken_commit(*_):
        raise OperationalError("COMMIT", {}, Exception("queda"))

    monkeypatch.setattr("sqlalchemy.engine.base.Connection._commit_impl", broken_commit)
    expect(client.post("/v1/devices/enrollment-codes", json={}, headers=user_token()), 503, "unavailable")


def public_pem(curve) -> str:
    key = ec.generate_private_key(curve).public_key()
    return key.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def test_secrets_are_not_cached(client, enroll, user_token):
    code = client.post("/v1/devices/enrollment-codes", json={}, headers=user_token()).json()["enrollment_code"]
    enrolled = client.post("/v1/device/enroll", json={"enrollment_code": code})
    credential = {k: enrolled.json()[k] for k in ("device_public_id", "device_key")}
    for response in (enrolled, client.post("/v1/device/token", json=credential)):
        assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "change",
    [
        {"LUPA_DEVICE_TOKEN_SECRET": "curto-demais"},
        {"LUPA_USER_JWT_PUBLIC_KEY": "nao-e-pem"},
        {"LUPA_USER_JWT_ISSUER": None},
        {"LUPA_DATABASE_URL": None},
        {"LUPA_DATABASE_URL": ""},
        {"LUPA_DATABASE_URL": "curto-demais"},
        {"LUPA_DATABASE_URL": "sqlite:///curto-demais"},
        {"LUPA_DATABASE_URL": "postgresql+psycopg://u:curto-demais@host:porta/x"},
        {"LUPA_USER_JWT_ISSUER": " "},
        {"LUPA_USER_JWT_AUDIENCE": ""},
        {"LUPA_DEVICE_TOKEN_SECRET": " " * 40},
        {"LUPA_STORAGE_SECRET_KEY": " " * 40},
        {"LUPA_STORAGE_ENDPOINT": "curto-demais"},
        {"LUPA_DEVICE_TOKEN_TTL_S": "3601"},
        {"LUPA_USER_JWT_PUBLIC_KEY": public_pem(ec.SECP384R1())},
    ],
)
def test_bad_configuration_stops_the_start(client, monkeypatch, change):
    for name, value in change.items():
        monkeypatch.delenv(name) if value is None else monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    try:
        with pytest.raises(ValidationError) as error, TestClient(app):
            pass
        assert "curto-demais" not in str(error.value)
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


def test_unknown_routes_and_methods(client):
    for method, path in [("GET", "/v1/nada"), ("PATCH", "/v1/devices"), ("GET", "/openapi.json"), ("GET", "/docs")]:
        response = client.request(method, path)
        assert response.status_code in (404, 405) and response.json()["code"] == "not_found"


def test_admin_actions_are_audited(client, db, user_token, enroll):
    enroll(A)
    with db.api.begin() as conn:
        set_tenant(conn, A)
        issued = scalar(
            conn,
            "SELECT count(*) FROM app.audit_events WHERE action = 'enrollment_code.issue' AND actor_id = :u",
            u=str(user_id(A, "municipal_admin")),
        )
        assert issued >= 1
        assert scalar(conn, "SELECT count(*) FROM app.audit_events WHERE action = 'device.enroll'") >= 1


def test_database_down_is_503(client, user_token, monkeypatch):
    from sqlalchemy import create_engine

    dead = create_engine("postgresql+psycopg://x:y@127.0.0.1:1/x", connect_args={"connect_timeout": 1})
    monkeypatch.setattr("lupa.db.get_engine", lambda: dead)
    for response in (client.get("/readyz"), client.get("/v1/me", headers=user_token())):
        expect(response, 503, "unavailable")
        assert int(response.headers["retry-after"]) >= 1
    assert client.get("/healthz").status_code == 200


def test_logs_have_no_secret(client, enroll, caplog, user_token):
    caplog.set_level("DEBUG")
    device = enroll(A)
    token = device_headers(client, device)["Authorization"].split()[1]
    user = user_token()["Authorization"].split()[1]
    client.get("/v1/me", headers={"Authorization": f"Bearer {user}"})
    for secret in (device["device_key"], token, user, str(A)):
        assert secret not in caplog.text


def test_device_token_is_bound_to_tenant_and_device(client, enroll):
    settings = get_settings()
    claims = jwt.decode(
        device_headers(client, enroll(B))["Authorization"].split()[1],
        settings.device_token_secret.get_secret_value(),
        algorithms=["HS256"],
        audience="lupa-device",
    )
    assert claims["tid"] == str(B)
    assert claims["exp"] - claims["iat"] == settings.device_token_ttl_s <= 3600


def test_expired_device_token(client, enroll):
    settings = get_settings()
    secret = settings.device_token_secret.get_secret_value()
    token = device_headers(client, enroll())["Authorization"].split()[1]
    claims = jwt.decode(token, secret, algorithms=["HS256"], audience="lupa-device")
    for seconds, status, code in ((5, 403, "wrong_principal"), (60, 401, "token_expired")):  # 5 s: tolerância
        old = jwt.encode({**claims, "exp": utcnow() - timedelta(seconds=seconds)}, secret, algorithm="HS256")
        expect(client.get("/v1/me", headers={"Authorization": f"Bearer {old}"}), status, code)


@pytest.mark.parametrize(
    "change",
    [
        ("municipalities", "active = false", "active = true", "id = :t"),
        ("memberships", "active = false", "active = true", "user_id = :u"),
        ("memberships", "role = 'auditor'", "role = 'municipal_admin'", "user_id = :u"),
    ],
    ids=["municipio-inativo", "emissor-desligado", "emissor-rebaixado"],
)
def test_code_depends_on_who_issued_it(client, db, user_token, change):
    table, off, on, where = change
    code = client.post("/v1/devices/enrollment-codes", json={}, headers=user_token(B)).json()["enrollment_code"]

    def update(value):
        with db.provision.begin() as conn:
            set_tenant(conn, B)
            who = {"t": B} if ":t" in where else {"u": user_id(B, "municipal_admin")}
            assert conn.execute(text(f"UPDATE app.{table} SET {value} WHERE {where}"), who).rowcount == 1

    update(off)
    try:
        expect(client.post("/v1/device/enroll", json={"enrollment_code": code}), 401, "credential_invalid")
    finally:
        update(on)
    assert client.post("/v1/device/enroll", json={"enrollment_code": code}).status_code == 201


def test_exceptions_do_not_reach_the_log(client, user_token, monkeypatch, caplog):
    secret = "segredo-na-excecao"

    def fail(*_, **__):
        raise RuntimeError(secret)

    with monkeypatch.context() as patch:
        patch.setattr("lupa.devices.new_secret", fail)
        expect(client.post("/v1/devices/enrollment-codes", json={}, headers=user_token()), 500, "unavailable")
        patch.setattr("lupa.devices.new_secret", lambda: secret)
        patch.setattr("lupa.devices.CODE_TTL", timedelta(hours=1))  # o banco recusa: CHECK de validade
        expect(client.post("/v1/devices/enrollment-codes", json={}, headers=user_token()), 500, "unavailable")
    own = [r for r in caplog.records if r.name == "lupa"]
    assert len(own) == 2 and "RuntimeError" in own[0].getMessage() and "23514" in own[1].getMessage()
    assert secret not in caplog.text and not any(r.exc_info for r in own)


def test_database_errors_hide_the_parameters(client):
    with pytest.raises(DBAPIError) as error, transaction() as conn:
        conn.execute(text("SELECT 1 / (:v)::int"), {"v": "nao-e-numero-secreto"})
    assert "hidden" in str(error.value) and get_engine().hide_parameters


def test_connection_has_time_limits(client):
    with transaction() as conn:
        assert (scalar(conn, "SHOW statement_timeout"), scalar(conn, "SHOW lock_timeout")) == ("15s", "5s")


def test_readyz_refuses_a_role_that_ignores_isolation(client, db, monkeypatch):
    monkeypatch.setattr("lupa.db.get_engine", lambda: db.admin)
    expect(client.get("/readyz"), 503, "unavailable")


def test_body_limit_on_every_route(client):
    """Sem credencial: o corpo é cortado no limite, com ou sem Content-Length."""
    for method, path in OPERATIONS:
        if (method, path) == ("POST", "/v1/photos") or method == "GET":
            continue
        for body in (b" " * 65537, iter([b" " * 40000, b" " * 40000])):
            response = client.request(
                method, path.replace("{id}", str(uuid4())), content=body, headers={"Content-Type": "application/json"}
            )
            if response.status_code != 404:  # rota de tarefa futura: ninguém lê o corpo
                expect(response, 422, "invalid_request")
