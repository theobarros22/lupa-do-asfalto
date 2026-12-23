"""Isolamento entre municípios no banco. IDs: docs/protocols/t00/a6-plano-de-ci-e-isolamento.md."""

import hashlib
import os
import threading
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from lupa.bootstrap import LOGINS, OWNER_ROLES
from lupa.db import set_tenant
from lupa.provision import MembershipConflict, NewMunicipality, provision

from .conftest import A, B, scalar, user_id

APP = ("api", "sanitizer", "detector", "janitor", "provision")
MATRIX = Path(__file__).with_name("access_matrix.txt")
TENANT_FREE = {"municipalities", "alembic_version"}
SAME_PHOTO = UUID("ffffffff-0000-4000-8000-000000000001")
# função SECURITY DEFINER -> (dono, único papel que executa)
DEFINER = {
    **dict.fromkeys(("resolve_membership", "resolve_device", "consume_enrollment_code"), ("lupa_resolver", "api")),
    **dict.fromkeys(("claim_sanitize_job", "complete_sanitize_job", "fail_sanitize_job"), ("lupa_queue", "sanitizer")),
    **dict.fromkeys(("claim_detect_job", "complete_detect_job", "fail_detect_job"), ("lupa_queue", "detector")),
}


@contextmanager
def denied(state="42501"):
    with pytest.raises(DBAPIError) as caught:
        yield caught
    assert caught.value.orig.sqlstate == state, caught.value.orig


def code_hash(value: str) -> bytes:
    return hashlib.sha256(value.encode()).digest()


@pytest.fixture(scope="module")
def seeded(db):
    """Os dois municípios têm aparelho, turno, auditoria e a mesma photo_id."""
    ids = {}
    for tenant in (A, B):
        with db.api.begin() as conn:
            set_tenant(conn, tenant)
            profile = scalar(conn, "SELECT id FROM app.camera_profiles")
            device, shift, code = uuid4(), uuid4(), uuid4()
            p = {"t": tenant, "d": device, "s": shift, "p": profile, "c": code, "photo": SAME_PHOTO}
            conn.execute(
                text("""INSERT INTO app.devices (tenant_id, id, public_id, key_hash) VALUES (:t, :d, :pub, :h)"""),
                {**p, "pub": f"dev_{device.hex}", "h": code_hash("chave")},
            )
            conn.execute(
                text("""INSERT INTO app.device_enrollment_codes (tenant_id, id, code_hash, created_by, expires_at)
                        VALUES (:t, :c, :h, :c, now() + interval '10 minutes')"""),
                {**p, "h": code_hash(f"codigo-{tenant}")},
            )
            conn.execute(
                text("""INSERT INTO app.shifts (tenant_id, id, device_id, camera_profile_id, app_version, started_at)
                        VALUES (:t, :s, :d, :p, '0.1.0', now())"""),
                p,
            )
            conn.execute(PHOTO, photo(p))
            conn.execute(
                text("""INSERT INTO app.audit_events (tenant_id, actor_type, actor_id, action, object_type,
                          object_id, request_id, outcome) VALUES (:t, 'user', 'x', 'x', 'x', 'x', 'x', 'allowed')"""),
                p,
            )
            ids[tenant] = p
    return ids


PHOTO = text("""
  INSERT INTO app.photos (tenant_id, id, shift_id, device_id, camera_profile_id, seq, captured_at, gps_at,
    capture_point, accuracy_m, heading_deg, speed_mps, width, height, sha256, raw_key, raw_expires_at, created_at)
  VALUES (:t, :photo, :s, :d, :p, :seq, now(), now(),
    ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography, :acc, :heading, :speed, :w, :h, :sha, 'quarentena/x',
    now() + make_interval(hours => :ttl), now())""")


APPROVE = """UPDATE app.photos SET processing_state = 'sanitized', privacy_state = 'approved', redacted_key = 'x',
  redacted_sha256 = sha256('x'), privacy_policy_version = 'v1', error_code = NULL WHERE id = :p"""


def photo(ids, **changes):
    base = {"seq": 0, "lon": -46.6333, "lat": -23.5505, "acc": 6.2, "heading": 125.0, "speed": 8.2}
    return {**base, "w": 1920, "h": 1080, "sha": bytes(32), "ttl": 23, **ids, **changes}


def tables(conn):
    rows = conn.execute(
        text("""SELECT c.relname, c.relrowsecurity AND c.relforcerowsecurity AS forced,
                  EXISTS (SELECT 1 FROM pg_policy p WHERE p.polrelid = c.oid) AS policy,
                  EXISTS (SELECT 1 FROM pg_attribute a WHERE a.attrelid = c.oid AND a.attname = 'tenant_id') AS tenant
                FROM pg_class c WHERE c.relnamespace = 'app'::regnamespace AND c.relkind IN ('r', 'p', 'v', 'm')""")
    )
    return {r.relname: r for r in rows}


def readable_column(conn, role, table):
    """Primeira coluna que o papel pode ler; None se não lê a tabela."""
    return conn.scalar(
        text("""SELECT quote_ident(attname) FROM pg_attribute WHERE attrelid = to_regclass(:t) AND attnum > 0
                AND NOT attisdropped AND has_column_privilege(:r, attrelid, attnum, 'SELECT')
                ORDER BY attnum LIMIT 1"""),
        {"t": f"app.{table}", "r": role},
    )


def test_db_01_every_table_is_protected(db, seeded):
    with db.admin.connect() as conn:
        found = tables(conn)
    assert len(found) == 11
    for name, row in found.items():
        if name == "alembic_version":
            continue
        assert row.forced and row.policy, name
        assert row.tenant or name in TENANT_FREE, name


@pytest.mark.parametrize("role", APP)
def test_db_01_reads_only_own_tenant(db, seeded, as_role, role):
    conn = as_role(role, A)
    login = f"lupa_login_{role}"
    seen = 0
    for table in tables(conn):
        if table == "alembic_version" or (role == "janitor" and table == "photos"):
            continue  # o janitor atravessa municípios de propósito; ver test_db_23
        key = "id" if table == "municipalities" else "tenant_id"
        if readable_column(conn, login, table):
            tenants = set(conn.scalars(text(f"SELECT {key} FROM app.{table}")))
            assert tenants <= {A}, (role, table)
            seen += len(tenants)
    assert seen or role in ("janitor",)


@pytest.mark.parametrize("role", APP)
def test_db_04_without_context_sees_nothing(db, seeded, as_role, role):
    for context in (None, ""):
        conn = as_role(role)
        if context == "":
            conn.execute(text("SELECT set_config('app.tenant_id', '', true)"))
        for table in tables(conn):
            if table == "alembic_version" or (role == "janitor" and table == "photos"):
                continue  # o janitor não tem município; ver test_db_23
            column = readable_column(conn, f"lupa_login_{role}", table)
            if column:
                assert scalar(conn, f"SELECT count({column}) FROM app.{table}") == 0, (role, table)


def test_db_01_owner_is_also_restricted(db, seeded):
    with db.migrator.connect() as conn:
        assert scalar(conn, "SELECT count(*) FROM app.devices") == 0


def test_db_01_update_does_not_reach_other_tenant(seeded, as_role):
    conn = as_role("api", A)
    changed = conn.execute(
        text("UPDATE app.devices SET revoked_at = now() WHERE id = :d"), {"d": seeded[B]["d"]}
    ).rowcount
    assert changed == 0
    everyone = dict(as_role("admin").execute(text("SELECT tenant_id, count(*) FROM app.shifts GROUP BY 1")).all())
    assert everyone[B] and conn.execute(text("UPDATE app.shifts SET state = state")).rowcount == everyone[A]


def test_db_02_cannot_write_into_other_tenant(seeded, as_role):
    with denied() as error:
        as_role("api", A).execute(
            text("INSERT INTO app.devices (tenant_id, id, public_id, key_hash) VALUES (:t, :i, 'x', :h)"),
            {"t": B, "i": uuid4(), "h": bytes(32)},
        )
    assert "row-level security" in str(error.value.orig)


def test_db_02_cannot_move_a_row_to_other_tenant(db, seeded):
    """Nenhum papel tem UPDATE em tenant_id; a política barra mesmo se um dia tiver."""
    with db.admin.connect() as conn:
        conn.execute(text("GRANT UPDATE (tenant_id) ON app.devices TO lupa_api"))
        conn.execute(text("SET LOCAL ROLE lupa_api"))
        set_tenant(conn, A)
        with denied():
            conn.execute(text("UPDATE app.devices SET tenant_id = :b"), {"b": B})


@pytest.mark.parametrize("field", ["s", "d", "p"])
def test_db_03_foreign_keys_do_not_cross_tenants(seeded, as_role, field):
    mixed = photo(seeded[A], photo=uuid4(), seq=9, **{field: seeded[B][field]})
    with denied("23503"):
        as_role("api", A).execute(PHOTO, mixed)


def test_db_03_photo_needs_the_device_of_the_shift(db, seeded, as_role):
    conn = as_role("api", A)
    other = uuid4()
    conn.execute(
        text("INSERT INTO app.devices (tenant_id, id, public_id, key_hash) VALUES (:t, :i, 'outro', :h)"),
        {"t": A, "i": other, "h": bytes(32)},
    )
    with denied("23503"):
        conn.execute(PHOTO, photo(seeded[A], photo=uuid4(), seq=9, d=other))


@pytest.mark.parametrize("ending", ["commit", "rollback", "error"])
def test_db_05_context_does_not_survive_the_transaction(db, seeded, ending):
    with db.api.connect() as conn:
        pid = scalar(conn, "SELECT pg_backend_pid()")
        conn.rollback()
        transaction = conn.begin()
        set_tenant(conn, A)
        assert scalar(conn, "SELECT count(*) FROM app.municipalities") == 1
        if ending == "error":
            with pytest.raises(DBAPIError):
                conn.execute(text("SELECT 1/0"))
        transaction.commit() if ending == "commit" else transaction.rollback()
        assert scalar(conn, "SELECT pg_backend_pid()") == pid
        assert scalar(conn, "SELECT count(*) FROM app.municipalities") == 0


def test_db_06_roles_have_no_special_power(db):
    with db.admin.connect() as conn:
        rows = conn.execute(text("SELECT * FROM pg_roles WHERE rolname LIKE 'lupa\\_%'")).all()
        owners = set(
            conn.scalars(
                text("SELECT DISTINCT relowner::regrole::text FROM pg_class WHERE relnamespace = 'app'::regnamespace")
            )
        )
    assert len(rows) == 13
    for r in rows:
        assert not (r.rolsuper or r.rolbypassrls or r.rolcreatedb or r.rolcreaterole or r.rolreplication), r.rolname
    assert not {r.rolname: r.rolcanlogin for r in rows}["lupa_queue"]
    assert not {r.rolname: r.rolcanlogin for r in rows}["lupa_resolver"]
    assert owners == {"lupa_migrator"}


def test_db_10_only_sanitizer_and_janitor_read_the_raw_key(seeded, as_role):
    for role in ("api", "detector", "provision"):
        with denied():
            as_role(role, A).execute(text("SELECT raw_key FROM app.photos"))
        with denied():
            as_role(role, A).execute(text("SELECT * FROM app.photos"))
    raw_key = "SELECT raw_key FROM app.photos WHERE id = :p"
    assert scalar(as_role("sanitizer", A), raw_key, p=SAME_PHOTO) == "quarentena/x"


@pytest.mark.parametrize("role", APP)
@pytest.mark.parametrize("statement", ["UPDATE app.audit_events SET action = 'y'", "DELETE FROM app.audit_events"])
def test_db_11_audit_is_append_only(seeded, as_role, role, statement):
    with denied():
        as_role(role, A).execute(text(statement))


def test_db_11_nobody_can_delete_or_truncate(db):
    with db.admin.connect() as conn:
        for table in tables(conn):
            for role in APP:
                for privilege in ("DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"):
                    assert not scalar(
                        conn,
                        "SELECT has_table_privilege(:r, :t, :p)",
                        r=f"lupa_login_{role}",
                        t=f"app.{table}",
                        p=privilege,
                    ), (role, table, privilege)


def test_db_13_14_15_security_definer_inventory(db):
    with db.admin.connect() as conn:
        rows = conn.execute(
            text("""SELECT proname, prosecdef, proowner::regrole::text AS owner, proconfig,
                      oid::regprocedure::text AS sig,
                      EXISTS (SELECT 1 FROM aclexplode(coalesce(proacl, acldefault('f', proowner)))
                              WHERE grantee = 0) AS pub
                    FROM pg_proc WHERE pronamespace = 'app'::regnamespace""")
        ).all()
        assert {r.proname for r in rows if r.prosecdef} == set(DEFINER)
        for r in rows:
            assert not r.pub, r.sig
            assert r.proconfig == ["search_path=pg_catalog, pg_temp"], r.sig
            if r.prosecdef:
                owner, executor = DEFINER[r.proname]
                assert r.owner == owner
                can = {
                    x
                    for x in APP
                    if scalar(conn, "SELECT has_function_privilege(:r, :f, 'EXECUTE')", r=f"lupa_login_{x}", f=r.sig)
                }
                assert can == {executor}, r.sig


def test_db_14_search_path_attack_does_not_change_the_result(db, seeded, as_role):
    with denied():
        as_role("api").execute(text("CREATE TEMP TABLE memberships (x int)"))
    for schema in ("app", "public"):
        assert not scalar(as_role("api"), "SELECT has_schema_privilege(current_user, :s, 'CREATE')", s=schema)
    # Mesmo para quem pudesse criar objetos: a função ignora homônimos da sessão.
    conn = as_role("admin")
    conn.execute(text("CREATE TEMP TABLE memberships AS SELECT * FROM app.memberships"))
    conn.execute(text("UPDATE pg_temp.memberships SET tenant_id = :b, role = 'municipal_admin'"), {"b": B})
    conn.execute(text("SET LOCAL search_path = pg_temp, app"))
    row = conn.execute(text("SELECT * FROM app.resolve_membership(:u)"), {"u": user_id(A, "auditor")}).one()
    assert (row.tenant_id, row.role) == (A, "auditor")


def test_db_17_nobody_belongs_to_the_owner_roles(db):
    with db.admin.connect() as conn:
        rows = conn.execute(
            text("""SELECT member::regrole::text AS member, admin_option, inherit_option, set_option
                    FROM pg_auth_members WHERE roleid IN ('lupa_queue'::regrole, 'lupa_resolver'::regrole)""")
        ).all()
        everyone = set(
            conn.execute(
                text("""SELECT roleid::regrole::text, member::regrole::text FROM pg_auth_members
                        WHERE roleid::regrole::text LIKE 'lupa%' OR member::regrole::text LIKE 'lupa%'""")
            )
        )
    assert len(rows) == 2
    assert {tuple(r) for r in rows} == {("lupa_migrator", True, False, False)}
    owners = {(r, "lupa_migrator") for r in OWNER_ROLES}
    assert everyone == owners | {(role, login) for login, role in LOGINS.items()}


def test_db_18_resolver_answers_only_for_valid_identity(seeded, as_role):
    conn = as_role("api")
    device = seeded[A]["d"]
    call = "SELECT count(*) FROM app.resolve_device(:p, :h)"
    assert scalar(conn, call, p=f"dev_{device.hex}", h=code_hash("chave")) == 1
    for public_id, key in [(f"dev_{device.hex}", "errada"), ("%", "chave"), (None, "chave"), ("dev_x", "chave")]:
        assert scalar(conn, call, p=public_id, h=code_hash(key)) == 0
    for user in (uuid4(), None):
        assert scalar(conn, "SELECT count(*) FROM app.resolve_membership(CAST(:u AS uuid))", u=user) == 0


def test_db_19_code_is_consumed_once_under_concurrency(db, seeded):
    results, barrier = [], threading.Barrier(6)

    def consume():
        with db.api.connect() as conn:
            barrier.wait()
            try:
                row = conn.execute(
                    text("SELECT * FROM app.consume_enrollment_code(:h)"), {"h": code_hash(f"codigo-{B}")}
                ).one()
                conn.commit()
                results.append(row.tenant_id)
            except DBAPIError as exc:
                results.append(exc.orig.sqlstate)

    threads = [threading.Thread(target=consume) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(map(str, results)) == sorted([str(B), *["LA002"] * 5])


def test_db_19_resolver_limits(db):
    """O papel dono das funções, atacado por dentro."""
    for statement, state in [
        ("SELECT id FROM app.photos", "42501"),
        ("SELECT id FROM app.municipalities", "42501"),
        ("UPDATE app.device_enrollment_codes SET expires_at = now()", "42501"),
        ("UPDATE app.device_enrollment_codes SET used_at = NULL", "42501"),
        ("UPDATE app.devices SET revoked_at = NULL", "42501"),
    ]:
        with db.admin.connect() as conn, denied(state):
            conn.execute(text("SET LOCAL ROLE lupa_resolver"))
            conn.execute(text(statement))
    with db.admin.connect() as conn:
        conn.execute(text("UPDATE app.device_enrollment_codes SET used_at = now()"))
        conn.execute(text("SET LOCAL ROLE lupa_resolver"))
        assert conn.execute(text("UPDATE app.device_enrollment_codes SET used_at = now()")).rowcount == 0


def test_db_20_only_one_wins_a_simultaneous_membership(db):
    person, results, barrier = uuid4(), [], threading.Barrier(2)

    def join(name):
        data = NewMunicipality(
            name=name, timezone="America/Sao_Paulo", members=[{"user_id": person, "role": "auditor"}]
        )
        barrier.wait()
        try:
            with db.provision.begin() as conn:
                provision(conn, data)
            results.append("ok")
        except MembershipConflict:
            results.append("conflito")

    threads = [threading.Thread(target=join, args=(n,)) for n in ("X", "Y")]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == ["conflito", "ok"]


def test_db_20_inactive_membership_frees_the_person(db):
    person = {"user_id": uuid4(), "role": "auditor"}
    first = NewMunicipality(name="Antigo", timezone="America/Sao_Paulo", members=[person])
    with db.provision.begin() as conn:
        provision(conn, first)
        conn.execute(text("UPDATE app.memberships SET active = false"))
    second = NewMunicipality(name="Novo", timezone="America/Sao_Paulo", members=[person])
    with db.provision.begin() as conn:
        provision(conn, second)
    with db.api.connect() as conn:
        found = conn.scalar(text("SELECT tenant_id FROM app.resolve_membership(:u)"), {"u": person["user_id"]})
    assert found == second.id


def test_db_20_one_active_membership_per_person(db):
    municipality = NewMunicipality(
        name="Terceiro",
        timezone="America/Sao_Paulo",
        members=[{"user_id": user_id(A, "auditor"), "role": "auditor"}],
    )
    with pytest.raises(MembershipConflict) as error, db.provision.begin() as conn:
        provision(conn, municipality)
    assert str(A) not in str(error.value) and "município" not in str(error.value)


def test_db_23_janitor_limits(db, seeded, as_role):
    conn = as_role("janitor")
    count = "SELECT count(id) FROM app.photos WHERE id = :p"
    assert scalar(conn, count, p=SAME_PHOTO) == 2  # vê que existem, para não apagar como órfão
    change = "UPDATE app.photos SET raw_deleted_at = now() WHERE id = :p"
    assert conn.execute(text(change), {"p": SAME_PHOTO}).rowcount == 0  # mas não altera antes do prazo
    for column in ("capture_point", "sha256", "device_id"):
        with denied():
            as_role("janitor").execute(text(f"SELECT {column} FROM app.photos"))
    for table in ("devices", "memberships", "shifts", "jobs"):
        with denied():
            as_role("janitor").execute(text(f"SELECT tenant_id FROM app.{table}"))
    with denied():
        as_role("janitor").execute(text("UPDATE app.photos SET raw_expires_at = now() + interval '9 days'"))


def test_janitor_expires_overdue_photos_of_both_tenants(db, seeded):
    overdue = uuid4()
    for tenant in (A, B):
        with db.api.begin() as conn:
            set_tenant(conn, tenant)
            sql = PHOTO.text.replace(
                "now() + make_interval(hours => :ttl), now())",
                "now() - interval '1 hour', now() - interval '24 hours')",
            )
            conn.execute(text(sql), photo(seeded[tenant], photo=overdue, seq=50))
    with db.janitor.begin() as conn:
        done = conn.execute(
            text("""UPDATE app.photos SET raw_deleted_at = now(), processing_state = 'failed', privacy_state = 'failed',
                      error_code = 'raw_expired' WHERE raw_expires_at <= now() AND raw_deleted_at IS NULL""")
        ).rowcount
    assert done == 2
    with db.sanitizer.begin() as conn:  # sanitizador atrasado não ressuscita a foto
        set_tenant(conn, A)
        assert conn.execute(text(APPROVE), {"p": overdue}).rowcount == 0


def test_failed_photo_stays_failed_for_everyone(db, seeded):
    states = {
        "vencida": "privacy_state = 'failed', error_code = 'raw_expired'",
        "aprovada": """privacy_state = 'approved', error_code = 'detect_error', redacted_key = 'x',
                       redacted_sha256 = sha256('x'), privacy_policy_version = 'v1'""",
    }
    back = {
        "vencida": "processing_state = 'received', privacy_state = 'pending', error_code = NULL",
        "aprovada": "processing_state = 'processed', error_code = NULL",
    }
    for name, state in states.items():
        for role in ("lupa_janitor", "postgres"):
            with db.admin.connect() as conn:
                conn.execute(
                    text(f"""UPDATE app.photos SET processing_state = 'failed', {state},
                               created_at = now() - interval '24 hours', raw_expires_at = now() - interval '1 hour'
                             WHERE id = :p"""),
                    {"p": SAME_PHOTO},
                )
                conn.execute(text(f"SET LOCAL ROLE {role}"))
                deleted = "UPDATE app.photos SET raw_deleted_at = NULL WHERE id = :p"
                assert conn.execute(text(deleted), {"p": SAME_PHOTO}).rowcount == 2, name
                with denied("LA004"):
                    conn.execute(text(f"UPDATE app.photos SET {back[name]} WHERE id = :p"), {"p": SAME_PHOTO})


def test_provisioning_is_audited(db):
    with db.admin.connect() as conn:
        sql = "SELECT count(*) FROM app.audit_events WHERE action = 'municipality.create' AND tenant_id = :t"
        assert [scalar(conn, sql, t=t) for t in (A, B)] == [1, 1]


BAD = {
    "nan accuracy": {"acc": float("nan")},
    "infinite accuracy": {"acc": float("inf")},
    "negative accuracy": {"acc": -1},
    "nan speed": {"speed": float("nan")},
    "heading 360": {"heading": 360.0},
    "nan heading": {"heading": float("nan")},
    "nan point": {"lon": float("nan")},
    "negative seq": {"seq": -1},
    "above 12 MP": {"w": 4001, "h": 3000},
    "overflowing size": {"w": 2147483647, "h": 2147483647},
    "short digest": {"sha": b"abc"},
    "retention above 24 h": {"ttl": 25},
    "already expired": {"ttl": -1},
}


@pytest.mark.parametrize("change", [pytest.param(v, id=k) for k, v in BAD.items()])
def test_ct_17_database_refuses_bad_values(seeded, as_role, change):
    with denied("23514"):
        as_role("api", A).execute(PHOTO, photo(seeded[A], **{"photo": uuid4(), "seq": 9, **change}))


def test_same_shift_and_seq_is_unique(seeded, as_role):
    with denied("23505"):
        as_role("api", A).execute(PHOTO, photo(seeded[A], photo=uuid4()))


@pytest.mark.parametrize(
    "change",
    [
        "processing_state = 'sanitized'",
        "processing_state = 'processed', privacy_state = 'approved'",
        "redacted_key = 'x', redacted_sha256 = sha256('x')",
        "processing_state = 'failed'",
        "error_code = 'sanitize_error'",
        "processing_state = 'inventado'",
        "privacy_state = 'approved', privacy_policy_version = 'v1'",
    ],
)
def test_redacted_image_only_exists_when_approved(seeded, as_role, change):
    with denied("23514"):
        as_role("sanitizer", A).execute(text(f"UPDATE app.photos SET {change}"))


@pytest.mark.parametrize("role", ["sanitizer", "detector"])
def test_workers_can_report_failure(seeded, as_role, role):
    changed = as_role(role, A).execute(
        text("UPDATE app.photos SET processing_state = 'failed', error_code = 'detect_error' WHERE id = :p"),
        {"p": SAME_PHOTO},
    )
    assert changed.rowcount == 1


def test_sanitizer_can_approve(seeded, as_role):
    assert as_role("sanitizer", A).execute(text(APPROVE), {"p": SAME_PHOTO}).rowcount == 1


def test_new_function_is_closed_by_default(db):
    with db.migrator.connect() as conn:
        conn.execute(text("CREATE FUNCTION app.nova() RETURNS int LANGUAGE sql AS 'SELECT 1'"))
        for role in APP:
            assert not scalar(
                conn, "SELECT has_function_privilege(:r, 'app.nova()', 'EXECUTE')", r=f"lupa_login_{role}"
            )


def test_privileges_and_policies_are_exactly_the_reviewed_ones(db):
    """Qualquer privilégio ou política a mais, ou a menos, precisa aparecer na revisão do diff."""
    current = access_matrix(db)
    if os.environ.get("LUPA_UPDATE_ACCESS_MATRIX"):
        MATRIX.write_text(current, encoding="utf-8", newline="\n")
    assert current == MATRIX.read_text(encoding="utf-8")


def access_matrix(db) -> str:
    with db.admin.connect() as conn:
        grants = conn.execute(
            text("""
            SELECT g.table_name, g.grantee, g.privilege_type,
              CASE WHEN count(*) = (SELECT count(*) FROM information_schema.columns c
                     WHERE c.table_schema = 'app' AND c.table_name = g.table_name)
                THEN '*' ELSE string_agg(g.column_name, ', ' ORDER BY g.column_name) END AS cols
            FROM information_schema.column_privileges g
            WHERE g.table_schema = 'app' AND g.grantee <> 'lupa_migrator' GROUP BY 1, 2, 3 ORDER BY 1, 2, 3""")
        ).all()
        policies = conn.execute(
            text("""SELECT tablename, policyname, permissive, cmd, array_to_string(roles, ', ') AS roles,
                      qual, with_check
                    FROM pg_policies WHERE schemaname = 'app' ORDER BY 1, 2""")
        ).all()
    lines = ["# Gerado do banco. Atualize com LUPA_UPDATE_ACCESS_MATRIX=1 e revise o diff.", "", "## Privilégios", ""]
    lines += [f"{g.table_name} | {g.grantee} | {g.privilege_type} | {g.cols}" for g in grants]
    lines += ["", "## Políticas", ""]
    for p in policies:
        rule = " ".join(f"{p.qual} CHECK {p.with_check}".split())
        lines.append(f"{p.tablename} | {p.policyname} | {p.permissive} | {p.cmd} | {p.roles} | {rule}")
    return "\n".join(lines) + "\n"
