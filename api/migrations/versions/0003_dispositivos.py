"""Perfis de câmera, dispositivos, códigos de cadastro e turnos."""

from migrations.helpers import drop_owned_function, finite, isolate, own_function, run

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    run(f"""
    CREATE TABLE app.camera_profiles (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL,
      -- O código já identifica a versão; nova calibração, novo código (ADR-0002 G-02).
      code text NOT NULL CHECK (code <> '' AND length(code) <= 64),
      orientation text NOT NULL,
      intrinsics jsonb NOT NULL DEFAULT '{{}}',
      calibration jsonb NOT NULL DEFAULT '{{}}',
      mounting_height_m real NOT NULL CHECK {finite("mounting_height_m", "> 0")},
      pitch_deg real NOT NULL CHECK {finite("pitch_deg", ">= -90", "<= 90")},
      resolution_w int NOT NULL CHECK (resolution_w > 0),
      resolution_h int NOT NULL CHECK (resolution_h > 0),
      calibration_report_hash text,
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id),
      UNIQUE (tenant_id, code)
    );
    CREATE TABLE app.devices (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL,
      public_id text NOT NULL UNIQUE,
      key_hash bytea NOT NULL CHECK (octet_length(key_hash) = 32),
      camera_profile_id uuid,
      last_seen_at timestamptz,
      revoked_at timestamptz,
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id),
      FOREIGN KEY (tenant_id, camera_profile_id) REFERENCES app.camera_profiles (tenant_id, id)
    );
    CREATE INDEX devices_page ON app.devices (tenant_id, created_at, id);
    CREATE TABLE app.device_enrollment_codes (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL,
      code_hash bytea NOT NULL UNIQUE CHECK (octet_length(code_hash) = 32),
      camera_profile_id uuid,
      created_by uuid NOT NULL,
      expires_at timestamptz NOT NULL,
      used_at timestamptz,
      used_by_device_id uuid,
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id),
      FOREIGN KEY (tenant_id, camera_profile_id) REFERENCES app.camera_profiles (tenant_id, id),
      FOREIGN KEY (tenant_id, used_by_device_id) REFERENCES app.devices (tenant_id, id),
      CHECK (used_by_device_id IS NULL OR used_at IS NOT NULL),
      CHECK (expires_at > created_at AND expires_at <= created_at + interval '15 minutes')
    );
    CREATE TABLE app.shifts (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL,
      device_id uuid NOT NULL,
      camera_profile_id uuid NOT NULL,
      app_version text NOT NULL CHECK (app_version <> '' AND length(app_version) <= 64),
      state text NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'closed')),
      started_at timestamptz NOT NULL,
      ended_at timestamptz,
      discard_counts jsonb,
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id),
      UNIQUE (tenant_id, id, device_id),
      FOREIGN KEY (tenant_id, device_id) REFERENCES app.devices (tenant_id, id),
      FOREIGN KEY (tenant_id, camera_profile_id) REFERENCES app.camera_profiles (tenant_id, id),
      CHECK (ended_at >= started_at),
      CHECK ((state = 'closed') = (ended_at IS NOT NULL AND discard_counts IS NOT NULL)),
      CHECK (state = 'closed' OR (ended_at IS NULL AND discard_counts IS NULL))
    );
    """)
    for table in ("camera_profiles", "devices", "device_enrollment_codes", "shifts"):
        isolate(table)
    run("""
    CREATE POLICY resolver_read ON app.devices FOR SELECT TO lupa_resolver USING (true);
    CREATE POLICY resolver_read ON app.device_enrollment_codes FOR SELECT TO lupa_resolver USING (true);
    -- Só marca como usado; nunca reabre (ADR-0002 F-01).
    CREATE POLICY resolver_consume ON app.device_enrollment_codes FOR UPDATE TO lupa_resolver
      USING (used_at IS NULL) WITH CHECK (used_at IS NOT NULL);
    GRANT SELECT ON app.devices, app.device_enrollment_codes TO lupa_resolver;
    GRANT UPDATE (used_at) ON app.device_enrollment_codes TO lupa_resolver;

    GRANT SELECT ON app.camera_profiles TO lupa_api, lupa_worker_detector;
    GRANT SELECT, INSERT ON app.camera_profiles TO lupa_provision;
    GRANT SELECT (tenant_id, id, public_id, camera_profile_id, last_seen_at, revoked_at, created_at),
          INSERT, UPDATE (last_seen_at, revoked_at) ON app.devices TO lupa_api;
    GRANT SELECT (tenant_id, id, camera_profile_id, created_by, expires_at, used_at, used_by_device_id,
          created_at), INSERT, UPDATE (used_by_device_id) ON app.device_enrollment_codes TO lupa_api;
    GRANT SELECT, INSERT, UPDATE (state, ended_at, discard_counts) ON app.shifts TO lupa_api;
    GRANT SELECT ON app.shifts TO lupa_worker_detector;

    CREATE FUNCTION app.resolve_device(p_public_id text, p_key_hash bytea)
      RETURNS TABLE (tenant_id uuid, device_id uuid, revoked boolean)
      LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp
      AS $$ SELECT d.tenant_id, d.id, d.revoked_at IS NOT NULL
              FROM app.devices d WHERE d.public_id = p_public_id AND d.key_hash = p_key_hash $$;

    CREATE FUNCTION app.consume_enrollment_code(p_code_hash bytea)
      RETURNS TABLE (tenant_id uuid, code_id uuid, camera_profile_id uuid)
      LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
      AS $$ BEGIN
        RETURN QUERY UPDATE app.device_enrollment_codes c SET used_at = now()
          WHERE c.code_hash = p_code_hash AND c.used_at IS NULL AND c.expires_at > now()
          RETURNING c.tenant_id, c.id, c.camera_profile_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'code_invalid' USING ERRCODE = 'LA002'; END IF;
      END $$;
    """)
    own_function("resolve_device(text, bytea)", "lupa_resolver", "lupa_api")
    own_function("consume_enrollment_code(bytea)", "lupa_resolver", "lupa_api")


def downgrade() -> None:
    drop_owned_function("consume_enrollment_code(bytea)", "lupa_resolver")
    drop_owned_function("resolve_device(text, bytea)", "lupa_resolver")
    run("DROP TABLE app.shifts, app.device_enrollment_codes, app.devices, app.camera_profiles;")
