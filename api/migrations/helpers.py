from alembic import op

TENANT_ROLES = "lupa_api, lupa_worker_sanitizer, lupa_worker_detector, lupa_provision"


def run(sql: str) -> None:
    op.get_bind().exec_driver_sql(sql.replace("%", "%%"))


def isolate(table: str, column: str = "tenant_id") -> None:
    """RLS habilitada e forçada, com a política normal do município (ADR-0002 D-16)."""
    run(f"""
    ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY;
    ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY;
    CREATE POLICY tenant_isolation ON app.{table} TO {TENANT_ROLES}
      USING ({column} = app.current_tenant()) WITH CHECK ({column} = app.current_tenant());
    """)


def finite(column: str, low: str, high: str = "< 'Infinity'") -> str:
    """No PostgreSQL NaN é maior que tudo: o limite superior é o que o recusa."""
    return f"({column} {low} AND {column} {high})"


def own_function(signature: str, owner: str, executor: str) -> None:
    """Entrega a função SECURITY DEFINER ao papel dedicado e libera só para quem a usa."""
    run(f"""
    REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION app.{signature} TO {executor};
    GRANT {owner} TO lupa_migrator WITH INHERIT FALSE, SET TRUE;
    GRANT CREATE ON SCHEMA app TO {owner};
    ALTER FUNCTION app.{signature} OWNER TO {owner};
    REVOKE CREATE ON SCHEMA app FROM {owner};
    REVOKE {owner} FROM lupa_migrator GRANTED BY lupa_migrator;
    """)


def drop_owned_function(signature: str, owner: str) -> None:
    run(f"""
    GRANT {owner} TO lupa_migrator WITH INHERIT TRUE, SET TRUE;
    DROP FUNCTION app.{signature};
    REVOKE {owner} FROM lupa_migrator GRANTED BY lupa_migrator;
    """)
