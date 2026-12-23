"""Foto em failed não sai de failed, para nenhum papel (ADR-0002 F-07).

A política failed_is_final cobre só os workers, e WITH CHECK não enxerga o estado anterior da linha.
"""

from migrations.helpers import run

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    run("""
    CREATE FUNCTION app.keep_failed() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp
      AS $$ BEGIN RAISE EXCEPTION 'failed_is_final' USING ERRCODE = 'LA004'; END $$;
    CREATE TRIGGER failed_is_final BEFORE UPDATE ON app.photos FOR EACH ROW
      WHEN (OLD.processing_state = 'failed' AND NEW.processing_state <> 'failed') EXECUTE FUNCTION app.keep_failed();
    """)


def downgrade() -> None:
    run("DROP TRIGGER failed_is_final ON app.photos; DROP FUNCTION app.keep_failed();")
