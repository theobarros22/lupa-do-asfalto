"""Exclusão dos originais, com banco e storage reais e sem nenhum worker rodando (ISO-STO-07, 08 e 12)."""

import os
import subprocess
import sys
from datetime import timedelta

import pytest
from sqlalchemy import text

from lupa import janitor
from lupa.db import set_tenant
from lupa.storage import StorageError

from .conftest import API, A, B, scalar
from .test_isolation import APPROVE

STATES = {
    "nunca reivindicada": "processing_state = 'received'",
    "presa em lease": "processing_state = 'sanitizing'",
    "privacy_failed": "processing_state = 'privacy_failed', privacy_state = 'failed', error_code = 'sanitize_error'",
    "tentativas esgotadas": "processing_state = 'failed', privacy_state = 'failed', error_code = 'sanitize_error'",
}


@pytest.fixture(autouse=True)
def clean(db, storage):
    """Só as fotos do teste: as demais teriam o original apagado junto."""
    with db.admin.begin() as conn:
        conn.execute(text("UPDATE app.photos SET raw_deleted_at = now() WHERE raw_deleted_at IS NULL"))
    for _, objects in storage.admin.list_raw():
        for key, _ in objects:
            storage.admin.delete_raw(key)


@pytest.fixture
def make(db, phone):
    """Foto enviada pela API e levada a um estado; devolve (id, chave)."""
    devices = {tenant: phone(tenant) for tenant in (A, B)}

    def run(tenant=A, state=None, overdue=False):
        photo_id = devices[tenant].upload()["photo_id"]
        with db.admin.begin() as conn:
            if state:
                conn.execute(text(f"UPDATE app.photos SET {state} WHERE id = :p"), {"p": photo_id})
            if overdue:
                conn.execute(
                    text("""UPDATE app.photos SET created_at = now() - interval '23 hours 1 minute',
                              raw_expires_at = now() - interval '1 minute' WHERE id = :p"""),
                    {"p": photo_id},
                )
            return photo_id, scalar(conn, "SELECT raw_key FROM app.photos WHERE id = :p", p=photo_id)

    return run


@pytest.fixture
def result(db):
    def run(photo_id):
        with db.admin.connect() as conn:
            row = conn.execute(text("SELECT * FROM app.photos WHERE id = :p"), {"p": photo_id}).one()
        return row.processing_state, row.privacy_state, row.error_code, row.raw_deleted_at is not None

    return run


def test_sto_07_08_overdue_originals_are_deleted_in_every_state(db, storage, make, result, raw_objects):
    photos = [make(tenant, state, overdue=True) for state in STATES.values() for tenant in (A, B)]
    assert {key for _, key in photos} <= raw_objects()
    assert janitor.expire(db.janitor, storage.janitor) == (8, 0)
    assert not {key for _, key in photos} & raw_objects()
    for photo_id, _ in photos:
        assert result(photo_id) == ("failed", "failed", "raw_expired", True)
    assert janitor.expire(db.janitor, storage.janitor) == (0, 0)


def test_sto_07_approved_original_is_deleted_at_once(db, storage, make, result, raw_objects):
    photo_id, key = make()
    with db.sanitizer.begin() as conn:
        set_tenant(conn, A)
        conn.execute(text(APPROVE), {"p": photo_id})
    assert janitor.expire(db.janitor, storage.janitor) == (1, 0)
    assert key not in raw_objects() and result(photo_id) == ("sanitized", "approved", None, True)


def test_sto_12_originals_in_time_are_kept(db, storage, make, result, raw_objects):
    photos = [make(tenant, state) for state in STATES.values() for tenant in (A, B)]
    before = [result(p) for p, _ in photos]
    assert janitor.expire(db.janitor, storage.janitor) == (0, 0)
    assert {key for _, key in photos} <= raw_objects() and [result(p) for p, _ in photos] == before


def test_failed_deletion_is_not_recorded_and_does_not_stop_the_others(db, storage, make, result, monkeypatch):
    (stuck, stuck_key), (fine, _) = make(overdue=True), make(B, overdue=True)
    delete = storage.janitor.delete_raw

    def sometimes(key):
        if key == stuck_key:
            raise StorageError("ClientError")
        delete(key)

    with monkeypatch.context() as patch:
        patch.setattr(storage.janitor, "delete_raw", sometimes)
        assert janitor.expire(db.janitor, storage.janitor) == (1, 1)
    # Já não pode ser aprovada, mas ainda não consta como apagada.
    assert result(stuck) == ("failed", "failed", "raw_expired", False) and result(fine)[3]
    assert janitor.expire(db.janitor, storage.janitor) == (1, 0) and result(stuck)[3]


def test_job_04_orphans_are_removed_and_live_originals_are_not(db, storage, make, raw_objects, monkeypatch):
    live = {make(tenant)[1] for tenant in (A, B)}
    orphans = {f"{tenant}/{'0' * 32}" for tenant in (A, B)}
    for key in orphans:
        storage.api.put_raw(key, b"x")
    assert janitor.sweep_orphans(db.janitor, storage.janitor) == (0, 0)  # recente: pode ser envio em andamento
    assert live | orphans == raw_objects()
    monkeypatch.setattr(janitor, "ORPHAN_AGE", -timedelta(minutes=1))  # como se tivesse passado o prazo
    assert janitor.sweep_orphans(db.janitor, storage.janitor) == (2, 0)
    assert raw_objects() == live


def test_photo_confirmed_while_the_janitor_works_is_kept(db, storage, make, raw_objects, monkeypatch):
    """O objeto já foi listado como antigo quando a foto é confirmada: a consulta vem depois da lista."""
    monkeypatch.setattr(janitor, "ORPHAN_AGE", -timedelta(minutes=1))
    pages, late = storage.janitor.list_raw, []

    def list_then_confirm():
        late.append(make()[1])
        yield from pages()

    monkeypatch.setattr(storage.janitor, "list_raw", list_then_confirm)
    assert janitor.sweep_orphans(db.janitor, storage.janitor) == (0, 0)
    assert raw_objects() == set(late)


def test_listing_goes_beyond_one_page(storage, monkeypatch):
    for n in range(5):
        storage.api.put_raw(f"{A}/{n:032x}", b"x")
    call = storage.janitor._call
    monkeypatch.setattr(
        storage.janitor, "_call", lambda op, **p: call(op, **p, **({"MaxKeys": 2} if op.startswith("list") else {}))
    )
    assert [len(objects) for _, objects in storage.janitor.list_raw()] == [2, 2, 1]


def test_command(db, storage, make, result):
    photo_id, key = make(overdue=True)
    env = {
        **os.environ,
        "LUPA_JANITOR_DATABASE_URL": db.janitor.url.render_as_string(hide_password=False),
        "LUPA_STORAGE_ENDPOINT": storage.endpoint,
        "LUPA_STORAGE_RAW_BUCKET": storage.admin.raw,
        "LUPA_STORAGE_REDACTED_BUCKET": storage.admin.redacted,
        "LUPA_STORAGE_ACCESS_KEY": "lupa-janitor",
        "LUPA_STORAGE_SECRET_KEY": storage.secret,
    }

    def run():
        return subprocess.run([sys.executable, "-m", "lupa.janitor"], cwd=API, env=env, capture_output=True, text=True)

    done = run()
    assert done.returncode == 0, done.stderr
    assert result(photo_id)[3] and "originais=1 orfaos=0 falhas=0" in done.stderr
    assert key not in done.stderr and str(A) not in done.stderr
    env["LUPA_STORAGE_ENDPOINT"] = "http://127.0.0.1:1"
    make(overdue=True)
    assert run().returncode == 1
