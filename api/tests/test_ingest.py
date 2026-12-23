"""Turnos e envio de fotos, com banco e storage reais. IDs: docs/protocols/t00/a6-plano-de-ci-e-isolamento.md."""

import asyncio
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from lupa import ingest
from lupa.db import get_engine, set_tenant
from lupa.main import app
from lupa.schemas import utcnow
from lupa.storage import StorageError

from .conftest import A, B, make_jpeg, scalar
from .test_api import conforms, expect
from .test_contract import PROTOCOLS

SHARED = json.loads((PROTOCOLS / "fixtures/captura-sintetica.json").read_text(encoding="utf-8"))
SHARED_JPEG = (PROTOCOLS / "fixtures" / SHARED["image_file"]).read_bytes()
MIB = 1024 * 1024


@pytest.fixture
def rows(db):
    """Fotos e tarefas de um photo_id no município, vistas pelo administrador."""

    def run(id_, tenant=A):
        with db.admin.connect() as conn:
            return tuple(
                scalar(conn, f"SELECT count(*) FROM app.{name} WHERE tenant_id = :t AND {key} = :p", t=tenant, p=id_)
                for name, key in (("photos", "id"), ("jobs", "target_id"))
            )

    return run


@pytest.fixture
def at_capture_time(monkeypatch):
    """A captura comum tem data fixa: sem isto o teste venceria em 30 dias."""
    monkeypatch.setattr(ingest, "utcnow", lambda: datetime(2026, 12, 7, 14, 45, tzinfo=UTC))


@pytest.mark.parametrize("tenant", [A, B])
def test_shared_capture_end_to_end(client, phone, rows, at_capture_time, storage, tenant):
    """ADR-0003 J-01 e J-02. A segunda rodada, em B, repete todos os IDs de A (ISO-API-11)."""
    device, meta = phone(tenant), SHARED["metadata"]
    post = lambda path, body: client.post(path, json=body, headers=device.headers)  # noqa: E731
    close = f"/v1/shifts/{meta['shift_id']}/close"

    expect(device.send(meta, SHARED_JPEG), 404, "not_found")  # foto antes do turno
    opened = conforms(post("/v1/shifts", SHARED["shift"]), "POST", "/v1/shifts", 201)
    assert (opened["state"], opened["ended_at"]) == ("open", None)
    assert conforms(post("/v1/shifts", SHARED["shift"]), "POST", "/v1/shifts", 200) == opened

    # O encerramento chega antes das fotos, e elas continuam aceitas.
    closed = conforms(post(close, SHARED["close"]), "POST", "/v1/shifts/{id}/close", 200)
    assert closed["state"] == "closed"
    other = {"ended_at": "2026-12-07T15:00:00Z", "discard_counts": {k: 9 for k in SHARED["close"]["discard_counts"]}}
    assert conforms(post(close, other), "POST", "/v1/shifts/{id}/close", 200) == closed
    assert conforms(post("/v1/shifts", SHARED["shift"]), "POST", "/v1/shifts", 200) == closed

    first, again = SHARED["expected"]["first_upload"], SHARED["expected"]["repeated_upload"]
    assert conforms(device.send(meta, SHARED_JPEG), "POST", "/v1/photos", first["status"]) == first["body"]
    # A resposta se perdeu: o aparelho repete os mesmos bytes, e outro metadado diferente não importa.
    for repeated in (meta, {**meta, "speed_mps": 1.0, "captured_at": "2020-01-01T00:00:00Z"}):
        ack = conforms(device.send(repeated, SHARED_JPEG), "POST", "/v1/photos", again["status"])
        assert ack == {**first["body"], "duplicate": again["duplicate"]}
    assert rows(meta["photo_id"], tenant) == (1, 1)

    status = conforms(
        client.get(f"/v1/photos/{meta['photo_id']}/status", headers=device.headers),
        "GET",
        "/v1/photos/{id}/status",
        200,
    )
    assert (status["processing_state"], status["privacy_state"], status["error_code"]) == ("received", "pending", None)


def test_what_is_stored(db, phone, storage):
    device = phone()
    meta = device.metadata(jpeg := make_jpeg(), heading_accuracy_deg=4.5, heading_source="gnss", fix_age_ms=123)
    assert device.send(meta, jpeg).status_code == 202
    with db.admin.connect() as conn:
        row = conn.execute(
            text("""SELECT *, ST_Y(capture_point::geometry) AS lat, ST_X(capture_point::geometry) AS lon,
                      raw_expires_at - created_at AS ttl FROM app.photos WHERE id = :p"""),
            {"p": meta["photo_id"]},
        ).one()
        job = conn.execute(text("SELECT * FROM app.jobs WHERE target_id = :p"), {"p": meta["photo_id"]}).one()
        profile = scalar(conn, "SELECT id FROM app.camera_profiles WHERE tenant_id = :t", t=A)
    assert (row.lat, row.lon, row.seq, row.fix_age_ms, row.heading_source) == (-23.5505, -46.6333, 1, 123, "gnss")
    assert [round(v, 3) for v in (row.accuracy_m, row.speed_mps, row.heading_deg, row.heading_accuracy_deg)] == [
        6.2,
        8.2,
        125,
        4.5,
    ]
    assert row.camera_profile_id == profile and row.ttl == timedelta(hours=23)
    assert row.captured_at == datetime.fromisoformat(meta["captured_at"])
    assert (job.tenant_id, job.job_type, job.state, job.attempts) == (A, "sanitize", "pending", 0)
    # ISO-STO-05: município e aleatório; nada que descreva a captura.
    assert re.fullmatch(rf"{A}/[0-9a-f]{{32}}", row.raw_key)
    assert row.raw_key.split("/")[1] not in (meta["photo_id"].replace("-", ""), meta["image"]["sha256"])
    stored = storage.sanitizer.client.get_object(Bucket=storage.admin.raw, Key=row.raw_key)["Body"].read()
    assert stored == jpeg


def test_shift_conflicts(client, phone):
    device, neighbour, other = phone(), phone(), phone(B)
    base = {**SHARED["shift"], "shift_id": str(uuid4())}
    create = lambda who, **change: client.post("/v1/shifts", json={**base, **change}, headers=who.headers)  # noqa: E731
    assert create(device).status_code == 201
    expect(create(device, started_at="2026-12-07T14:20:00.001Z"), 409, "shift_conflict")
    expect(create(device, app_version="0.1.1"), 409, "shift_conflict")
    expect(create(device, camera_profile="nao-existe"), 422, "invalid_request")
    expect(create(neighbour), 409, "shift_conflict")
    assert create(other).status_code == 201  # em outro município, o mesmo ID é outro turno
    # O mesmo instante escrito com outro fuso não é divergência.
    assert create(device, started_at="2026-12-07T11:20:00-03:00").status_code == 200


def test_close_checks(client, phone):
    device, neighbour, other = phone(), phone(), phone(B)
    close = lambda who, shift, **change: client.post(  # noqa: E731
        f"/v1/shifts/{shift}/close",
        json={**SHARED["close"], "ended_at": utcnow().isoformat(), **change},
        headers=who.headers,
    )
    for who, shift in ((neighbour, device.shift_id), (other, device.shift_id), (device, uuid4())):
        expect(close(who, shift), 404, "not_found")
    expect(close(device, device.shift_id, ended_at="2020-01-01T00:00:00Z"), 422, "invalid_request")
    assert close(device, device.shift_id).json()["state"] == "closed"


@pytest.mark.parametrize("value", ["9999-12-31T23:59:59-23:59", "0001-01-01T00:00:00+23:59"])
def test_dates_outside_the_calendar_are_422(client, phone, value):
    body = {**SHARED["shift"], "shift_id": str(uuid4()), "started_at": value}
    expect(client.post("/v1/shifts", json=body, headers=phone().headers), 422, "invalid_request")


def test_simultaneous_shift_creation(client, phone):
    device, body = phone(), {**SHARED["shift"], "shift_id": str(uuid4())}
    with ThreadPoolExecutor(8) as pool:
        codes = list(
            pool.map(lambda _: client.post("/v1/shifts", json=body, headers=device.headers).status_code, range(8))
        )
    assert sorted(codes) == [200] * 7 + [201]


def test_api_07_photo_for_a_shift_of_someone_else(phone, raw_objects, rows):
    device, neighbour, other = phone(), phone(), phone(B)
    before = raw_objects()
    for shift in (neighbour.shift_id, other.shift_id, str(uuid4())):
        meta = device.metadata(jpeg := make_jpeg(), shift_id=shift)
        expect(device.send(meta, jpeg), 404, "not_found")
        assert rows(meta["photo_id"]) == (0, 0)
    assert raw_objects() == before


def test_api_08_status_is_scoped(client, phone, user_token):
    device, neighbour, other = phone(), phone(), phone(B)
    url = f"/v1/photos/{device.upload()['photo_id']}/status"
    ghost = f"/v1/photos/{uuid4()}/status"
    for headers in (neighbour.headers, other.headers, user_token(B), user_token(B, "auditor")):
        seen, missing = (expect(client.get(u, headers=headers), 404, "not_found") for u in (url, ghost))
        assert seen["message"] == missing["message"]
    for role in ("municipal_admin", "reviewer", "auditor"):
        conforms(client.get(url, headers=user_token(A, role)), "GET", "/v1/photos/{id}/status", 200)
    for path in (url, ghost):
        expect(client.get(path, headers=user_token(A, "field_operator")), 403, "role_forbidden")
    expect(client.get(url), 401, "credential_invalid")
    expect(client.get(url, headers=device.headers, params={"tenant_id": str(A)}), 422, "invalid_request")


def device_calls(client, device, headers=None):
    jpeg = make_jpeg()
    meta = json.dumps(device.metadata(jpeg)).encode()
    headers = headers or device.headers
    files = {"metadata": (None, meta, "application/json"), "image": ("f.jpg", jpeg, "image/jpeg")}
    yield client.post("/v1/shifts", json={**SHARED["shift"], "shift_id": str(uuid4())}, headers=headers)
    yield client.post(f"/v1/shifts/{device.shift_id}/close", json=SHARED["close"], headers=headers)
    yield client.post("/v1/photos", files=files, headers=headers)


def test_user_token_on_device_routes(client, phone, user_token):
    for response in device_calls(client, phone(), user_token()):
        expect(response, 403, "wrong_principal")


def revoke(client, user_token, device):
    page = client.get("/v1/devices", params={"limit": 200}, headers=user_token()).json()
    found = next(d["id"] for d in page["items"] if d["device_public_id"] == device.public_id)
    assert client.post(f"/v1/devices/{found}/revoke", json={"reason": "teste"}, headers=user_token()).status_code == 200


def test_api_13_revoked_device_is_stopped_at_once(client, phone, user_token, raw_objects):
    device = phone()
    photo_id = device.upload()["photo_id"]
    revoke(client, user_token, device)
    before = raw_objects()
    for response in device_calls(client, device):
        expect(response, 401, "device_revoked")
    expect(client.get(f"/v1/photos/{photo_id}/status", headers=device.headers), 401, "device_revoked")
    assert raw_objects() == before


def test_api_13_revoked_during_the_upload_is_not_confirmed(client, phone, user_token, rows, monkeypatch):
    device, put = phone(), ingest.get_storage().put_raw

    def put_then_revoke(key, jpeg):
        put(key, jpeg)
        revoke(client, user_token, device)

    monkeypatch.setattr(ingest.get_storage(), "put_raw", put_then_revoke)
    meta = device.metadata(jpeg := make_jpeg())
    expect(device.send(meta, jpeg), 401, "device_revoked")
    assert rows(meta["photo_id"]) == (0, 0)


def test_conflicting_photos(phone, rows):
    device, neighbour, other = phone(), phone(), phone(B)
    meta = device.metadata(jpeg := make_jpeg())
    assert device.send(meta, jpeg).status_code == 202
    another = make_jpeg()
    digest = {"image": device.metadata(another)["image"]}
    expect(device.send({**meta, **digest}, another), 409, "photo_digest_conflict")
    expect(device.send({**meta, "photo_id": str(uuid4())}, jpeg), 409, "photo_seq_conflict")
    # Outro aparelho do município não recebe confirmação da foto alheia.
    expect(neighbour.send({**meta, "shift_id": neighbour.shift_id}, jpeg), 409, "photo_digest_conflict")
    # ISO-API-11: em outro município, é foto nova.
    assert other.send({**meta, "shift_id": other.shift_id}, jpeg).status_code == 202
    assert rows(meta["photo_id"], A) == rows(meta["photo_id"], B) == (1, 1)


@pytest.mark.parametrize("same_id", [True, False], ids=["mesmo-id", "mesma-sequencia"])
def test_simultaneous_copies_make_one_photo_and_one_job(phone, rows, same_id):
    """A checagem prévia não vê a outra tentativa: quem decide é o banco."""
    device = phone()
    meta = device.metadata(jpeg := make_jpeg())
    copies = [meta if same_id else {**meta, "photo_id": str(uuid4())} for _ in range(8)]
    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(lambda m: device.send(m, jpeg), copies))
    codes = sorted(r.status_code for r in answers)
    assert codes == ([200] * 7 + [202] if same_id else [202] + [409] * 7), [r.text for r in answers]
    done = [rows(m["photo_id"]) for m in copies]
    assert done == [(1, 1)] * 8 if same_id else sorted(done) == [(0, 0)] * 7 + [(1, 1)]


def test_race_lost_after_the_check(phone, rows, monkeypatch):
    """Determinístico: a outra tentativa confirma entre a checagem e o registro desta."""
    device, storage = phone(), ingest.get_storage()
    put, meta = storage.put_raw, device.metadata(jpeg := make_jpeg())

    def slow_put(key, data):
        monkeypatch.setattr(storage, "put_raw", put)
        assert device.send(meta, jpeg).status_code == 202
        put(key, data)

    monkeypatch.setattr(storage, "put_raw", slow_put)
    assert device.send(meta, jpeg).json()["duplicate"] is True
    assert rows(meta["photo_id"]) == (1, 1)


def test_fifty_simultaneous_uploads(client, phone, rows, user_token):
    device = phone()
    photos = [(device.metadata(j := make_jpeg((640, 480))), j) for _ in range(50)]
    with ThreadPoolExecutor(50) as pool:
        sent = [pool.submit(device.send, *p) for p in photos]
        me = [pool.submit(client.get, "/v1/me", headers=user_token()) for _ in range(10)]
        assert [f.result().status_code for f in sent] == [202] * 50
        assert [f.result().status_code for f in me] == [200] * 10
    assert all(rows(m["photo_id"]) == (1, 1) for m, _ in photos)


def test_no_connection_is_held_while_decoding_or_storing(phone, monkeypatch):
    device, held = phone(), []

    def watch(target, name):
        original = getattr(target, name)

        def wrapper(*args):
            held.append(get_engine().pool.checkedout())
            return original(*args)

        monkeypatch.setattr(target, name, wrapper)

    watch(ingest, "check_image")
    watch(ingest.get_storage(), "put_raw")
    device.upload()
    assert held == [0, 0]


# --- conteúdo recusado ---


def broken_images():
    good = make_jpeg((640, 480), quality=95)
    png = b"\x89PNG\r\n\x1a\n" + good
    huge_header = bytearray(good)
    at = huge_header.index(b"\xff\xc0") + 5
    huge_header[at : at + 4] = b"\xff\xff\xff\xff"
    scans = make_jpeg((64, 48), progressive=True)
    start = scans.index(b"\xff\xda")
    return {
        "vazia": b"",
        "png": png,
        "texto": b"nao sou imagem",
        "so-os-magic-bytes": b"\xff\xd8\xff",
        "cortada": good[: len(good) // 2],
        "cabecalho-gigante": bytes(huge_header),
        "varreduras-demais": scans[:start] + scans[start:-2] * 101 + b"\xff\xd9",
    }


@pytest.mark.parametrize("name", list(broken_images()))
def test_broken_images_are_422(phone, rows, raw_objects, name):
    jpeg, device, before = broken_images()[name], phone(), raw_objects()
    meta = device.metadata(make_jpeg((640, 480)))
    meta["image"]["sha256"] = hashlib.sha256(jpeg).hexdigest()
    if name == "cabecalho-gigante":
        meta["image"].update(width=65535, height=65535)
    if name == "varreduras-demais":
        meta["image"].update(width=64, height=48)
    expect(device.send(meta, jpeg), 422, "invalid_image")
    assert rows(meta["photo_id"]) == (0, 0) and raw_objects() == before


def test_twelve_megapixels(phone):
    device = phone()
    device_photo = lambda size: (device.metadata(j := make_jpeg(size, (90, 90, 90))), j)  # noqa: E731
    assert device.send(*device_photo((4000, 3000))).status_code == 202
    expect(device.send(*device_photo((4001, 3000))), 422, "invalid_image")


@pytest.mark.parametrize("change", [{"width": 65}, {"height": 47}, {"width": 48, "height": 64}, {"sha256": "0" * 64}])
def test_image_must_match_the_metadata(phone, change):
    device = phone()
    meta = device.metadata(jpeg := make_jpeg())
    meta["image"].update(change)
    expect(device.send(meta, jpeg), 422, "invalid_image")


@pytest.mark.parametrize(
    ("offset", "ok"),
    [
        (timedelta(minutes=4), True),
        (timedelta(minutes=6), False),
        (timedelta(days=-29, hours=-23), True),
        (timedelta(days=-30, minutes=-1), False),
    ],
)
def test_capture_clock(phone, offset, ok):
    device = phone()
    meta = device.metadata(jpeg := make_jpeg(), captured_at=(utcnow() + offset).isoformat())
    response = device.send(meta, jpeg)
    assert response.status_code == 202 if ok else expect(response, 422, "capture_out_of_range")


def test_camera_profile_must_be_the_one_of_the_shift(db, phone):
    with db.provision.begin() as conn:
        set_tenant(conn, A)
        conn.execute(
            text("""INSERT INTO app.camera_profiles (tenant_id, id, code, orientation, mounting_height_m, pitch_deg,
                      resolution_w, resolution_h) VALUES (:t, :i, 'outro-v1', 'front', 1, 1, 1, 1)"""),
            {"t": A, "i": uuid4()},
        )
    device = phone()
    for code in ("nao-existe", "outro-v1"):
        meta = device.metadata(jpeg := make_jpeg(), camera_profile=code)
        expect(device.send(meta, jpeg), 422, "invalid_request")


@pytest.mark.parametrize(
    "change",
    [
        {"tenant_id": str(B)},
        {"seq": -1},
        {"seq": 2**31},
        {"speed_mps": 1e300},
        {"speed_mps": 1e-300},
        {"fix_age_ms": 2001},
        {"camera_profile": "a\x00b"},
    ],
    ids=str,
)
def test_bad_metadata_is_422(phone, change):
    device = phone()
    meta = {**device.metadata(jpeg := make_jpeg()), **change}
    body = expect(device.send(meta, jpeg), 422, "invalid_request")
    assert str(B) not in body["message"]


@pytest.mark.parametrize("raw", [b"", b"{", b"\xff\xfe", b"[" * 60_000, b"[]", b'{"seq": NaN}'])
def test_unreadable_metadata_is_422(phone, raw):
    expect(phone().send(raw, make_jpeg()), 422, "invalid_request")


def part(name, body=b"x", extra=b""):
    return b'--b\r\nContent-Disposition: form-data; name="' + name + b'"' + extra + b"\r\n\r\n" + body + b"\r\n"


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"lixo",
        part(b"metadata") + b"--b--",
        part(b"image") + b"--b--",
        part(b"metadata") + part(b"image"),  # sem o delimitador final: envio cortado
        part(b"metadata") + part(b"image") + part(b"image") + b"--b--",
        part(b"metadata") + part(b"image") + part(b"tenant_id") + b"--b--",
        b"--b\r\nContent-Type: image/jpeg\r\n\r\nx\r\n--b--",
        b"--b\r\nX: " + b"y" * 10_000,
    ],
)
def test_multipart_has_exactly_two_parts(client, phone, body):
    headers = {**phone().headers, "Content-Type": "multipart/form-data; boundary=b"}
    expect(client.post("/v1/photos", content=body, headers=headers), 422, "invalid_request")


@pytest.mark.parametrize(
    "kind", ["application/json", "multipart/form-data", "multipart/form-data; boundary=" + "b" * 999]
)
def test_wrong_content_type(client, phone, kind):
    headers = {**phone().headers, "Content-Type": kind}
    expect(client.post("/v1/photos", content=b"{}", headers=headers), 422, "invalid_request")


def test_image_part_without_filename_is_accepted(client, phone):
    """O contrato não exige filename; o aparelho pode omitir. A ordem das partes também é livre."""
    device = phone()
    meta = device.metadata(jpeg := make_jpeg())
    body = part(b"image", jpeg) + part(b"metadata", json.dumps(meta).encode()) + b"--b--\r\n"
    headers = {**device.headers, "Content-Type": "multipart/form-data; boundary=b"}
    assert client.post("/v1/photos", content=body, headers=headers).status_code == 202


# --- limites do corpo ---


def raw_request(headers: dict, chunks, path="/v1/photos") -> tuple[int, int]:
    """Fala ASGI direto. Devolve (status, bytes que a API leu): o cliente de testes esconderia o segundo."""
    read, status = 0, []

    async def receive():
        nonlocal read
        chunk = next(chunks, None)
        read += len(chunk or b"")
        return {"type": "http.request", "body": chunk or b"", "more_body": chunk is not None}

    async def send(message):
        if message["type"] == "http.response.start":
            status.append(message["status"])

    scope = {"type": "http", "method": "POST", "path": path, "query_string": b"", "http_version": "1.1"}
    scope["headers"] = [(k.lower().encode(), v.encode()) for k, v in headers.items()]
    asyncio.run(app(scope, receive, send))
    return status[0], read


def endless(first: bytes):
    yield first
    while True:
        yield b"x" * 65536


@pytest.mark.parametrize(
    ("first", "limit"),
    [
        (part(b"image", b"")[:-2], 5 * MIB),
        (part(b"metadata", b"")[:-2], 65536),
        (b"", ingest.MAX_BODY),  # nunca chega um delimitador
    ],
    ids=["imagem", "metadata", "sem-parte"],
)
def test_body_without_length_stops_at_the_limit(phone, first, limit):
    headers = {**phone().headers, "Content-Type": "multipart/form-data; boundary=b"}
    status, read = raw_request(headers, endless(first))
    assert status == 413 and read <= limit + 2 * 65536


def test_body_limit_counts_everything(phone, monkeypatch):
    """O teto do corpo vale mesmo se o limite por parte deixasse passar."""
    monkeypatch.setattr(ingest, "PART_LIMITS", dict.fromkeys(ingest.PART_LIMITS, 10**12))
    headers = {**phone().headers, "Content-Type": "multipart/form-data; boundary=b"}
    status, read = raw_request(headers, endless(part(b"image", b"")[:-2]))
    assert status == 413 and read <= ingest.MAX_BODY + 65536


def test_declared_length_above_the_limit_reads_nothing(phone):
    headers = {**phone().headers, "Content-Type": "multipart/form-data; boundary=b", "Content-Length": str(6 * MIB)}
    assert raw_request(headers, endless(b"")) == (413, 0)


def test_unauthorized_body_is_never_read():
    headers = {"Content-Type": "multipart/form-data; boundary=b", "Authorization": "Bearer x"}
    assert raw_request(headers, endless(b"")) == (401, 0)


def test_other_routes_stop_reading_at_the_limit():
    headers = {"Content-Type": "application/json"}
    status, read = raw_request(headers, endless(b""), "/v1/device/token")
    assert status == 422 and read <= 3 * 65536


def test_five_mebibytes(phone):
    device, limit = phone(), 5 * MIB
    base = make_jpeg()
    exact = base + bytes(limit - len(base))  # bytes depois do fim do JPEG são ignorados pelo decodificador
    assert device.send(device.metadata(exact), exact).status_code == 202
    expect(device.send(device.metadata(exact + b"x"), exact + b"x"), 413, "payload_too_large")


# --- falhas de infraestrutura ---


def test_storage_down_is_503_and_the_retry_works(client, phone, rows, monkeypatch):
    device, storage = phone(), ingest.get_storage()
    meta = device.metadata(jpeg := make_jpeg())
    with monkeypatch.context() as patch:
        from lupa.storage import connect

        patch.setattr(storage, "client", connect("http://127.0.0.1:1", "us-east-1", "x", "x" * 16))
        for response in (device.send(meta, jpeg), client.get("/readyz")):
            expect(response, 503, "unavailable")
            assert int(response.headers["retry-after"]) >= 1
        assert client.get("/healthz").status_code == 200
    assert rows(meta["photo_id"]) == (0, 0)
    assert device.send(meta, jpeg).status_code == 202


def test_readyz_needs_the_preparation(client, storage, monkeypatch):
    monkeypatch.setattr(ingest.get_storage(), "redacted", "lupa-nao-preparado")
    expect(client.get("/readyz"), 503, "unavailable")


def test_database_down_after_the_object(phone, rows, raw_objects, monkeypatch):
    """Sobra um órfão, nunca uma foto sem objeto; a repetição funciona. A limpeza está em test_janitor."""
    device, storage = phone(), ingest.get_storage()
    put, meta, before = storage.put_raw, device.metadata(jpeg := make_jpeg()), raw_objects()
    dead = create_engine("postgresql+psycopg://x:y@127.0.0.1:1/x", connect_args={"connect_timeout": 1})
    with monkeypatch.context() as patch:

        def put_then_lose_the_database(key, data):
            put(key, data)
            patch.setattr("lupa.db.get_engine", lambda: dead)

        patch.setattr(storage, "put_raw", put_then_lose_the_database)
        expect(device.send(meta, jpeg), 503, "unavailable")
    assert rows(meta["photo_id"]) == (0, 0) and len(raw_objects() - before) == 1
    assert device.send(meta, jpeg).status_code == 202
    assert rows(meta["photo_id"]) == (1, 1) and len(raw_objects() - before) == 2


def test_photo_and_job_are_saved_together(db, phone, rows):
    with db.admin.begin() as conn:
        conn.execute(text("REVOKE INSERT (input_version) ON app.jobs FROM lupa_api"))
    try:
        device = phone()
        meta = device.metadata(jpeg := make_jpeg())
        expect(device.send(meta, jpeg), 500, "unavailable")
        assert rows(meta["photo_id"]) == (0, 0)
    finally:
        with db.admin.begin() as conn:
            conn.execute(text("GRANT INSERT (input_version) ON app.jobs TO lupa_api"))


def test_upload_that_took_too_long_is_not_registered(phone, rows, monkeypatch):
    """Depois de 1 h o janitor trataria o objeto como órfão: a foto ficaria sem original (J-08)."""
    device, storage = phone(), ingest.get_storage()
    put, meta = storage.put_raw, device.metadata(jpeg := make_jpeg())

    def suspended(key, data):
        put(key, data)
        monkeypatch.setattr(ingest, "utcnow", lambda: utcnow() + timedelta(minutes=6))

    monkeypatch.setattr(storage, "put_raw", suspended)
    expect(device.send(meta, jpeg), 503, "unavailable")
    assert rows(meta["photo_id"]) == (0, 0)


def test_log_02_errors_reveal_nothing(phone, storage, monkeypatch, caplog):
    """Erro provocado por A: só code, message e request_id, sem SQL, chave, bucket ou município."""
    caplog.set_level("DEBUG")
    device, other = phone(), phone(B)
    shared = other.upload()
    jpeg = make_jpeg()

    def fail(*_):
        raise StorageError("ClientError")

    responses = [
        device.send(device.metadata(jpeg, shift_id=other.shift_id), jpeg),
        device.send(device.metadata(jpeg, speed_mps=1e300), jpeg),
        device.send(b'{"segredo": "' + str(B).encode() + b'"}', jpeg),
    ]
    monkeypatch.setattr(ingest.get_storage(), "put_raw", fail)
    responses.append(device.send(device.metadata(jpeg), jpeg))
    assert [r.status_code for r in responses] == [404, 422, 422, 503]
    forbidden = [str(A), str(B), other.shift_id, shared["photo_id"], storage.admin.raw, "INSERT", "app.", "segredo"]
    for response in responses:
        assert set(response.json()) == {"code", "message", "request_id"}
        assert not [f for f in forbidden if f in response.text]
    own_log = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("lupa"))
    assert own_log and not [f for f in (*forbidden, device.headers["Authorization"][7:]) if f in own_log]
