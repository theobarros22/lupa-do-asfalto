"""Fila de tarefas, com um worker de teste. IDs: docs/protocols/t00/a6-plano-de-ci-e-isolamento.md."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import text

from lupa.db import set_tenant

from .conftest import A, B, scalar
from .test_isolation import APPROVE, denied

LEASE = "interval '5 minutes'"


@pytest.fixture(autouse=True)
def empty_queue(db):
    """Cada teste começa sem tarefa aberta de outro."""
    with db.admin.begin() as conn:
        conn.execute(text("DELETE FROM app.jobs"))


@pytest.fixture
def photo(phone):
    devices = {}

    def run(tenant=A) -> str:
        if tenant not in devices:
            devices[tenant] = phone(tenant)
        return devices[tenant].upload()["photo_id"]

    return run


def claim(conn, kind="sanitize"):
    return conn.execute(text(f"SELECT * FROM app.claim_{kind}_job({LEASE})")).first()


def complete(conn, job, kind="sanitize", token=None):
    extra = ", 'v1'" if kind == "sanitize" else ""
    sql = text(f"SELECT app.complete_{kind}_job(:j, :k{extra})")
    conn.execute(sql, {"j": job.job_id, "k": token or job.lease_token})


def fail(conn, job, retryable=True, kind="sanitize"):
    sql = text(f"SELECT app.fail_{kind}_job(:j, :k, 'teste', :r)")
    return conn.scalar(sql, {"j": job.job_id, "k": job.lease_token, "r": retryable})


def take(engine, kind="sanitize"):
    """Como o worker de verdade: reserva, confirma e só então trabalha."""
    with engine.begin() as conn:
        return claim(conn, kind)


def rewind(db, job, column):
    with db.admin.begin() as conn:
        sql = f"UPDATE app.jobs SET {column} = now() - interval '1 second' WHERE id = :j AND tenant_id = :t"
        assert conn.execute(text(sql), {"j": job.job_id, "t": job.tenant_id}).rowcount == 1


def state(db, job):
    with db.admin.connect() as conn:
        return conn.execute(text("SELECT * FROM app.jobs WHERE id = :j"), {"j": job.job_id}).one()


def photo_state(db, photo_id):
    with db.admin.connect() as conn:
        sql = "SELECT processing_state, privacy_state, error_code FROM app.photos WHERE id = :p"
        return tuple(conn.execute(text(sql), {"p": photo_id}).one())


def give_up(conn, job):
    set_tenant(conn, job.tenant_id)
    sql = """UPDATE app.photos SET processing_state = 'failed', privacy_state = 'failed',
               error_code = 'sanitize_error' WHERE id = :p"""
    assert conn.execute(text(sql), {"p": job.target_id}).rowcount == 1


def with_token(job, token):
    return SimpleNamespace(job_id=job.job_id, lease_token=token)


def test_job_01_06_each_function_serves_both_tenants_and_one_type(db, photo):
    expected = [(A, photo(A)), (B, photo(B)), (A, photo(A)), (B, photo(B))]
    done = []
    for _ in expected:
        job = take(db.sanitizer)
        assert (job.state, job.attempts) == ("running", 1)
        with db.sanitizer.begin() as conn:
            set_tenant(conn, job.tenant_id)
            assert conn.execute(text(APPROVE), {"p": job.target_id}).rowcount == 1
            complete(conn, job)
        done.append((job.tenant_id, str(job.target_id)))
    assert done == expected and take(db.sanitizer) is None
    detects = []
    while job := take(db.detector, "detect"):
        detects.append((job.tenant_id, str(job.target_id)))
        with db.detector.begin() as conn:
            set_tenant(conn, job.tenant_id)
            complete(conn, job, "detect")
    assert sorted(detects) == sorted(expected)


def test_job_02_wrong_token_is_refused(db, photo):
    photo(A), photo(B)
    first, second = take(db.sanitizer), take(db.sanitizer)
    before = state(db, first)
    for tenant, token in [(A, uuid4()), (A, second.lease_token), (B, first.lease_token), (None, first.lease_token)]:
        for action in ("complete", "fail"):
            with db.sanitizer.connect() as conn, denied("LA003"):
                if tenant:
                    set_tenant(conn, tenant)
                if action == "complete":
                    complete(conn, first, token=token)
                else:
                    fail(conn, with_token(first, token))
    with db.sanitizer.connect() as conn, denied("LA003"):
        set_tenant(conn, A)
        fail(conn, with_token(first, None))
    assert state(db, first) == before


def test_job_02_09_expired_lease_goes_to_another_worker(db, photo):
    photo()
    old = take(db.sanitizer)
    assert take(db.sanitizer) is None
    rewind(db, old, "lease_until")
    with db.sanitizer.connect() as conn, denied("LA003"):  # vencido, mesmo sem ninguém ter retomado
        set_tenant(conn, A)
        complete(conn, old)
    new = take(db.sanitizer)
    assert (new.job_id, new.attempts) == (old.job_id, 2) and new.lease_token != old.lease_token
    with db.sanitizer.connect() as conn, denied("LA003"):
        set_tenant(conn, A)
        complete(conn, old)
    with db.sanitizer.begin() as conn:
        set_tenant(conn, A)
        complete(conn, new)
    assert state(db, new).state == "done"
    with db.sanitizer.connect() as conn, denied("LA003"):  # repetição da conclusão
        set_tenant(conn, A)
        complete(conn, new)


def test_job_03_same_target_in_both_tenants(db, phone):
    shared = str(uuid4())
    for tenant in (A, B):
        phone(tenant).upload(photo_id=shared)
    jobs = [take(db.sanitizer), take(db.sanitizer)]
    assert {j.tenant_id for j in jobs} == {A, B} and {str(j.target_id) for j in jobs} == {shared}


def test_job_07_worker_reads_only_the_claimed_tenant(db, photo, as_role):
    photo(A), photo(B)
    for role in ("sanitizer", "detector"):
        assert scalar(as_role(role), "SELECT count(id) FROM app.jobs") == 0
        assert set(as_role(role, B).scalars(text("SELECT tenant_id FROM app.jobs"))) == {B}
        with denied():
            as_role(role, A).execute(text("SELECT lease_token FROM app.jobs"))
    with denied():
        as_role("api", A).execute(text("SELECT id FROM app.jobs"))


def test_job_06_08_nobody_acts_on_the_other_type(db, photo, as_role):
    photo()
    job = take(db.sanitizer)
    for role, other in (("detector", "sanitize"), ("sanitizer", "detect"), ("api", "sanitize"), ("janitor", "detect")):
        for call in (claim, lambda c, k: complete(c, job, k), lambda c, k: fail(c, job, kind=k)):
            with denied():
                call(as_role(role), other)
    with denied("LA003"):  # a função certa, com um job do outro tipo e o token verdadeiro
        complete(as_role("detector", A), job, "detect")
    for role in ("api", "sanitizer", "detector", "janitor", "provision"):
        for sql in ("UPDATE app.jobs SET state = 'done'", "DELETE FROM app.jobs"):
            with denied():
                as_role(role, A).execute(text(sql))
    insert = """INSERT INTO app.jobs (tenant_id, job_type, target_id, input_version)
                VALUES (:t, :k, gen_random_uuid(), 'v1')"""
    for role, tenant, kind in (("sanitizer", A, "detect"), ("api", A, "detect"), ("api", B, "sanitize")):
        with denied():
            as_role(role, A).execute(text(insert), {"t": tenant, "k": kind})


def test_db_16_queue_owner_limits(db, photo):
    photo()
    for sql in (
        "SELECT id FROM app.photos",
        "DELETE FROM app.jobs",
        "UPDATE app.jobs SET tenant_id = tenant_id",
        "UPDATE app.jobs SET job_type = 'detect'",
        "UPDATE app.jobs SET target_id = target_id",
        f"INSERT INTO app.jobs (tenant_id, job_type, target_id, input_version) VALUES ('{A}', 'sanitize', '{A}', 'x')",
    ):
        with db.admin.connect() as conn, denied():
            conn.execute(text("SET LOCAL ROLE lupa_queue"))
            conn.execute(text(sql))


def test_job_09_no_job_is_delivered_twice(db, photo):
    for tenant in (A, B) * 5:
        photo(tenant)
    with ThreadPoolExecutor(8) as pool:
        jobs = [j for j in pool.map(lambda _: take(db.sanitizer), range(16)) if j]
    assert len(jobs) == 10 == len({j.job_id for j in jobs}) == len({j.lease_token for j in jobs})


def test_job_09_locked_job_is_skipped(db, photo, as_role):
    photo(), photo()
    first = claim(as_role("sanitizer"))  # sem confirmar: a linha segue travada
    assert claim(as_role("sanitizer")).job_id != first.job_id


def test_job_11_success_creates_one_detect_job_with_the_approval(db, photo):
    photo_id = photo()
    job = take(db.sanitizer)
    count = "SELECT count(*) FROM app.jobs WHERE job_type = 'detect' AND target_id = :p AND tenant_id = :t"
    with db.sanitizer.connect() as conn:  # queda entre aprovar a foto e concluir o job
        set_tenant(conn, A)
        conn.execute(text(APPROVE), {"p": photo_id})
        complete(conn, job)
        conn.rollback()
    assert photo_state(db, photo_id)[1] == "pending" and state(db, job).state == "running"
    with db.sanitizer.begin() as conn:
        set_tenant(conn, A)
        conn.execute(text(APPROVE), {"p": photo_id})
        complete(conn, job)
    with db.admin.connect() as conn:
        assert scalar(conn, count, p=photo_id, t=A) == 1


def test_job_11_failure_waits_longer_each_time_and_then_stops(db, photo):
    photo_id, waits = photo(), []
    for attempt in range(1, 6):
        job = take(db.sanitizer)
        assert job.attempts == attempt
        with db.sanitizer.begin() as conn:
            set_tenant(conn, A)
            now = scalar(conn, "SELECT now()")
            result = fail(conn, job)
            if result == "failed":
                give_up(conn, job)
        row = state(db, job)
        assert (row.state, row.error_code) == (
            ("pending" if attempt < 5 else "failed"),
            "teste",
        ) and row.state == result
        if attempt < 5:
            waits.append(round((row.next_run_at - now).total_seconds()))
            assert take(db.sanitizer) is None  # ainda na espera
            rewind(db, job, "next_run_at")
    assert waits == [30, 60, 120, 240]
    assert photo_state(db, photo_id) == ("failed", "failed", "sanitize_error")
    assert take(db.sanitizer) is None and take(db.detector, "detect") is None


def test_final_failure_does_not_retry(db, photo):
    photo()
    job = take(db.sanitizer)
    with db.sanitizer.begin() as conn:
        set_tenant(conn, A)
        assert fail(conn, job, retryable=False) == "failed"
    assert take(db.sanitizer) is None


def test_worker_that_always_crashes_also_ends_in_failure(db, photo):
    """Ninguém chama fail: na sexta retomada o job volta como failed, para o worker encerrar a foto."""
    photo_id = photo()
    for attempt in range(1, 6):
        job = take(db.sanitizer)
        assert (job.state, job.attempts) == ("running", attempt)
        rewind(db, job, "lease_until")
    with db.sanitizer.begin() as conn:
        last = claim(conn)
        assert (last.state, last.lease_token) == ("failed", None)
        give_up(conn, last)
    assert photo_state(db, photo_id) == ("failed", "failed", "sanitize_error")
    assert state(db, last).error_code == "lease_expired" and take(db.sanitizer) is None


@pytest.mark.parametrize("lease", ["NULL", "interval '0'", "interval '-1 hour'", "interval '2 hours'"])
def test_lease_has_limits(as_role, lease):
    with denied("22023"):
        as_role("sanitizer").execute(text(f"SELECT app.claim_sanitize_job({lease})"))


def test_error_code_is_only_a_code(db, photo, as_role):
    photo()
    job = take(db.sanitizer)
    with denied("23514"):
        as_role("sanitizer", A).execute(
            text("SELECT app.fail_sanitize_job(:j, :k, 'Placa ABC1D23 ilegível', true)"),
            {"j": job.job_id, "k": job.lease_token},
        )
