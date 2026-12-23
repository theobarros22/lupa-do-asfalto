"""Auditoria, só de inclusão."""

from migrations.helpers import isolate, run

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    run("""
    CREATE TABLE app.audit_events (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL DEFAULT gen_random_uuid(),
      actor_type text NOT NULL CHECK (actor_type IN ('user', 'device', 'worker', 'support')),
      actor_id text NOT NULL,
      action text NOT NULL,
      object_type text NOT NULL,
      object_id text NOT NULL,
      reason text CHECK (length(reason) <= 500),
      request_id text NOT NULL,
      outcome text NOT NULL CHECK (outcome IN ('allowed', 'denied', 'error')),
      occurred_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id)
    );
    CREATE INDEX audit_events_time ON app.audit_events (tenant_id, occurred_at);
    """)
    isolate("audit_events")
    run("""
    GRANT SELECT, INSERT ON app.audit_events TO lupa_api;
    GRANT INSERT ON app.audit_events TO lupa_worker_sanitizer, lupa_worker_detector, lupa_provision;
    """)


def downgrade() -> None:
    run("DROP TABLE app.audit_events;")
