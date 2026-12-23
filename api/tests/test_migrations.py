import pytest
from sqlalchemy import text

from .conftest import A, downgrade, municipality, upgrade

# Tudo o que define o isolamento: colunas, constraints, índices, políticas, privilégios, funções e membros.
CATALOG = {
    "columns": """SELECT c.relname, a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull, a.attacl::text
        FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid
        WHERE c.relnamespace = 'app'::regnamespace AND c.relkind = 'r' AND a.attnum > 0""",
    "tables": """SELECT relname, relrowsecurity, relforcerowsecurity, relowner::regrole::text, relacl::text
        FROM pg_class WHERE relnamespace = 'app'::regnamespace""",
    "constraints": """SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid) FROM pg_constraint
        WHERE connamespace = 'app'::regnamespace""",
    "indexes": "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'app'",
    "policies": """SELECT tablename, policyname, permissive, roles::text, cmd, qual, with_check FROM pg_policies
        WHERE schemaname = 'app'""",
    "functions": """SELECT oid::regprocedure::text, proowner::regrole::text, prosecdef, proconfig::text, proacl::text,
        prosrc FROM pg_proc WHERE pronamespace = 'app'::regnamespace""",
    "triggers": """SELECT pg_get_triggerdef(oid) FROM pg_trigger WHERE NOT tgisinternal
        AND tgrelid::regclass::text LIKE 'app.%'""",
    "schema": "SELECT nspacl::text FROM pg_namespace WHERE nspname = 'app'",
    "defaults": "SELECT defaclrole::regrole::text, defaclobjtype, defaclacl::text FROM pg_default_acl",
    "members": """SELECT roleid::regrole::text, member::regrole::text, admin_option, inherit_option, set_option
        FROM pg_auth_members WHERE roleid::regrole::text LIKE 'lupa%'""",
}


def snapshot(db):
    with db.admin.connect() as conn:
        return {k: sorted(map(str, conn.execute(text(sql)))) for k, sql in CATALOG.items()}


def test_db_12_up_down_up_is_identical(server):
    db = server()
    upgrade(db)
    first = snapshot(db)
    downgrade(db)
    with db.admin.connect() as conn:
        left = set(conn.scalars(text("SELECT relname FROM pg_class WHERE relnamespace = 'app'::regnamespace")))
        functions = conn.scalar(text("SELECT count(*) FROM pg_proc WHERE pronamespace = 'app'::regnamespace"))
    assert left <= {"alembic_version", "alembic_version_pkc"}
    assert functions == 0
    upgrade(db)
    assert snapshot(db) == first


def test_each_step_goes_down_and_up(server):
    db = server()
    upgrade(db)
    full = snapshot(db)
    for revision in ("0006", "0005", "0004", "0003", "0002", "0001"):
        downgrade(db, revision)
        upgrade(db)
        assert snapshot(db) == full, revision


def test_failed_migration_leaves_nothing_behind(server):
    db = server()
    upgrade(db, "0002")
    with db.admin.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE app.shifts (x int)")  # faz a 0003 falhar no meio
    try:
        upgrade(db)
        raise AssertionError("a migration deveria falhar")
    except Exception as exc:
        assert "shifts" in str(exc)
    with db.admin.begin() as conn:
        assert conn.scalar(text("SELECT to_regclass('app.devices')")) is None
        assert conn.scalar(text("SELECT version_num FROM app.alembic_version")) == "0002"
        conn.exec_driver_sql("DROP TABLE app.shifts")
    upgrade(db)


def test_bootstrap_is_idempotent(server):
    from lupa.bootstrap import bootstrap

    db = server()
    upgrade(db)
    before = snapshot(db)
    passwords = {"lupa_migrator": db.migrator.url.password, "lupa_login_api": db.api.url.password}
    with db.admin.begin() as conn:
        bootstrap(conn, passwords)
    assert snapshot(db) == before
    with db.api.connect() as conn:
        assert conn.scalar(text("SELECT 1")) == 1
    assert municipality(A).id == A


def test_bootstrap_refuses_an_unexpected_membership(server):
    from lupa.bootstrap import bootstrap

    db = server()
    with db.admin.connect() as conn:  # papéis são do servidor: tudo é desfeito ao final
        conn.exec_driver_sql("GRANT lupa_queue TO lupa_login_api")
        with pytest.raises(RuntimeError, match="lupa_queue"):
            bootstrap(conn, {"lupa_migrator": db.migrator.url.password})
        conn.rollback()
