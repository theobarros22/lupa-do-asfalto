"""Municípios, secretarias e vínculos."""

from migrations.helpers import drop_owned_function, isolate, own_function, run

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    run("""
    CREATE TABLE app.municipalities (
      id uuid PRIMARY KEY,
      name text NOT NULL CHECK (name <> ''),
      timezone text NOT NULL CHECK (timezone <> ''),
      settings jsonb NOT NULL DEFAULT '{}',
      active boolean NOT NULL DEFAULT true,
      created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE app.departments (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL,
      name text NOT NULL CHECK (name <> ''),
      type text NOT NULL CHECK (type <> ''),
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id),
      UNIQUE (tenant_id, name)
    );
    CREATE TABLE app.memberships (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      user_id uuid NOT NULL,
      department_id uuid,
      role text NOT NULL CHECK (role IN ('municipal_admin', 'reviewer', 'field_operator', 'auditor')),
      active boolean NOT NULL DEFAULT true,
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, user_id),
      FOREIGN KEY (tenant_id, department_id) REFERENCES app.departments (tenant_id, id)
    );
    -- Um vínculo ativo por pessoa em todo o sistema (ADR-0002 D-16, item 5).
    CREATE UNIQUE INDEX memberships_one_active ON app.memberships (user_id) WHERE active;
    """)
    isolate("municipalities", "id")
    isolate("departments")
    isolate("memberships")
    run("""
    CREATE POLICY resolver_read ON app.memberships FOR SELECT TO lupa_resolver USING (true);
    GRANT SELECT ON app.memberships TO lupa_resolver;
    GRANT SELECT ON app.municipalities, app.departments, app.memberships TO lupa_api;
    GRANT SELECT (id, settings) ON app.municipalities TO lupa_worker_detector;
    GRANT SELECT, INSERT ON app.municipalities, app.departments, app.memberships TO lupa_provision;
    GRANT UPDATE (name, timezone, settings, active) ON app.municipalities TO lupa_provision;
    GRANT UPDATE (name, type) ON app.departments TO lupa_provision;
    GRANT UPDATE (role, department_id, active) ON app.memberships TO lupa_provision;

    CREATE FUNCTION app.resolve_membership(p_user_id uuid)
      RETURNS TABLE (tenant_id uuid, role text, department_id uuid)
      LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp
      AS $$ SELECT m.tenant_id, m.role, m.department_id
              FROM app.memberships m WHERE m.user_id = p_user_id AND m.active $$;
    """)
    own_function("resolve_membership(uuid)", "lupa_resolver", "lupa_api")


def downgrade() -> None:
    drop_owned_function("resolve_membership(uuid)", "lupa_resolver")
    run("DROP TABLE app.memberships, app.departments, app.municipalities;")
