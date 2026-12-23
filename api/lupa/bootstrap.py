"""Preparação do servidor PostgreSQL, uma vez por banco, com um administrador.

Papéis são globais no servidor e a extensão PostGIS exige superusuário; por isso ficam fora das
migrations, que rodam como lupa_migrator, sem superusuário.

    LUPA_ADMIN_DATABASE_URL=... LUPA_PASSWORD_MIGRATOR=... python -m lupa.bootstrap
"""

import os

from sqlalchemy import Connection, create_engine, text

APP_ROLES = ("lupa_api", "lupa_worker_sanitizer", "lupa_worker_detector", "lupa_janitor", "lupa_provision")
OWNER_ROLES = ("lupa_queue", "lupa_resolver")  # só donos de função; ninguém é membro (ADR E-03, F-03)
LOGINS = {
    "lupa_login_api": "lupa_api",
    "lupa_login_sanitizer": "lupa_worker_sanitizer",
    "lupa_login_detector": "lupa_worker_detector",
    "lupa_login_janitor": "lupa_janitor",
    "lupa_login_provision": "lupa_provision",
}
SAFE = "NOSUPERUSER NOBYPASSRLS NOREPLICATION NOCREATEDB"


def bootstrap(conn: Connection, passwords: dict[str, str]) -> None:
    """Idempotente. `passwords` usa o nome do login; login sem senha não é criado."""

    def ddl(sql: str) -> None:
        conn.execute(text(sql))

    def ensure(role: str, options: str) -> None:
        if not conn.scalar(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role}):
            ddl(f"CREATE ROLE {role}")
        ddl(f"ALTER ROLE {role} {SAFE} {options}")

    def set_password(role: str) -> None:
        literal = conn.scalar(text("SELECT quote_literal(:p)"), {"p": passwords[role]})
        conn.exec_driver_sql(f"ALTER ROLE {role} PASSWORD {literal}".replace("%", "%%"))

    ddl("SELECT pg_advisory_xact_lock(7203001)")
    for role in APP_ROLES + OWNER_ROLES:
        ensure(role, "NOLOGIN NOCREATEROLE")
    ensure("lupa_migrator", "LOGIN NOCREATEROLE NOINHERIT")
    set_password("lupa_migrator")
    for role in OWNER_ROLES:
        # ADMIN permite à migration trocar o dono da função; sem herdar nem assumir o papel.
        ddl(f"GRANT {role} TO lupa_migrator WITH ADMIN TRUE, INHERIT FALSE, SET FALSE")
    for login, role in LOGINS.items():
        if login in passwords:
            ensure(login, "LOGIN NOCREATEROLE INHERIT")
            set_password(login)
            ddl(f"GRANT {role} TO {login} WITH ADMIN FALSE, INHERIT TRUE, SET FALSE")

    expected = {(role, "lupa_migrator") for role in OWNER_ROLES} | {(r, login) for login, r in LOGINS.items()}
    actual = conn.execute(
        text("""SELECT r.rolname, m.rolname FROM pg_auth_members a JOIN pg_roles r ON r.oid = a.roleid
                JOIN pg_roles m ON m.oid = a.member
                WHERE starts_with(r.rolname, 'lupa_') OR starts_with(m.rolname, 'lupa_')""")
    )
    if extra := {tuple(r) for r in actual} - expected:
        raise RuntimeError(f"Vínculos de papel inesperados; revogue antes de seguir: {sorted(extra)}")

    ddl("CREATE EXTENSION IF NOT EXISTS postgis")
    ddl("CREATE SCHEMA IF NOT EXISTS app AUTHORIZATION lupa_migrator")
    ddl("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    db = conn.scalar(text("SELECT quote_ident(current_database())"))
    ddl(f"REVOKE ALL ON DATABASE {db} FROM PUBLIC")
    ddl(f"GRANT CONNECT ON DATABASE {db} TO lupa_migrator, {', '.join(APP_ROLES)}")


def main() -> None:
    names = ("lupa_migrator", *LOGINS)
    env = {n: os.environ.get("LUPA_PASSWORD_" + n.removeprefix("lupa_").upper()) for n in names}
    if not env["lupa_migrator"]:
        raise SystemExit("Defina LUPA_PASSWORD_MIGRATOR.")
    engine = create_engine(os.environ["LUPA_ADMIN_DATABASE_URL"], hide_parameters=True)
    with engine.begin() as conn:
        bootstrap(conn, {k: v for k, v in env.items() if v})
    print("Papéis, extensão e schema prontos.")


if __name__ == "__main__":
    main()
