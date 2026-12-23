"""Função de contexto do município e acesso ao schema."""

from migrations.helpers import run

revision = "0001"
down_revision = None

ROLES = "lupa_api, lupa_worker_sanitizer, lupa_worker_detector, lupa_janitor, lupa_provision, lupa_queue, lupa_resolver"


def upgrade() -> None:
    run(f"""
    ALTER DEFAULT PRIVILEGES IN SCHEMA app REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
    ALTER DEFAULT PRIVILEGES REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
    CREATE FUNCTION app.current_tenant() RETURNS uuid LANGUAGE sql STABLE
      SET search_path = pg_catalog, pg_temp
      AS $$ SELECT nullif(current_setting('app.tenant_id', true), '')::uuid $$;
    GRANT USAGE ON SCHEMA app TO {ROLES};
    GRANT EXECUTE ON FUNCTION app.current_tenant() TO {ROLES};
    """)


def downgrade() -> None:
    run(f"""
    REVOKE USAGE ON SCHEMA app FROM {ROLES};
    DROP FUNCTION app.current_tenant();
    ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO PUBLIC;
    """)
