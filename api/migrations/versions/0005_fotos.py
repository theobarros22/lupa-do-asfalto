"""Fotos, estado de privacidade e acesso do janitor."""

from migrations.helpers import finite, isolate, run

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    run(f"""
    CREATE TABLE app.photos (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL,
      shift_id uuid NOT NULL,
      device_id uuid NOT NULL,
      camera_profile_id uuid NOT NULL,
      seq int NOT NULL CHECK (seq >= 0),
      captured_at timestamptz NOT NULL,
      gps_at timestamptz NOT NULL,
      -- Ao converter para geography, o PostGIS traz coordenada fora da faixa para dentro dela, com
      -- aviso: quem recusa faixa inválida é a API. Aqui só dá para barrar ponto vazio ou NaN.
      capture_point public.geography(Point, 4326) NOT NULL CHECK (
        NOT public.ST_IsEmpty(capture_point::public.geometry)
        AND public.ST_Y(capture_point::public.geometry) BETWEEN -90 AND 90
        AND public.ST_X(capture_point::public.geometry) BETWEEN -180 AND 180),
      accuracy_m real NOT NULL CHECK {finite("accuracy_m", ">= 0")},
      heading_deg real CHECK {finite("heading_deg", ">= 0", "< 360")},
      heading_accuracy_deg real CHECK {finite("heading_accuracy_deg", ">= 0", "<= 180")},
      heading_source text CHECK (heading_source IN ('gnss', 'bussola')),
      speed_mps real CHECK {finite("speed_mps", ">= 0")},
      fix_age_ms int CHECK (fix_age_ms BETWEEN 0 AND 2000),
      width int NOT NULL CHECK (width > 0),
      height int NOT NULL CHECK (height > 0),
      sha256 bytea NOT NULL CHECK (octet_length(sha256) = 32),
      raw_key text NOT NULL,
      raw_expires_at timestamptz NOT NULL,
      raw_deleted_at timestamptz,
      redacted_key text,
      redacted_sha256 bytea CHECK (octet_length(redacted_sha256) = 32),
      processing_state text NOT NULL DEFAULT 'received' CHECK (processing_state IN
        ('received', 'sanitizing', 'sanitized', 'detecting', 'processed', 'privacy_failed', 'failed')),
      privacy_state text NOT NULL DEFAULT 'pending' CHECK (privacy_state IN ('pending', 'approved', 'failed')),
      privacy_policy_version text,
      error_code text CHECK (error_code IN ('raw_expired', 'sanitize_error', 'detect_error')),
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id),
      UNIQUE (tenant_id, shift_id, seq),
      FOREIGN KEY (tenant_id, shift_id, device_id) REFERENCES app.shifts (tenant_id, id, device_id),
      FOREIGN KEY (tenant_id, camera_profile_id) REFERENCES app.camera_profiles (tenant_id, id),
      CHECK (width::bigint * height <= 12000000),
      CHECK (raw_expires_at > created_at AND raw_expires_at <= created_at + interval '24 hours'),
      CHECK ((redacted_key IS NULL) = (redacted_sha256 IS NULL)),
      CHECK (redacted_key IS NULL OR privacy_state = 'approved'),
      CHECK (privacy_state <> 'approved' OR (redacted_key IS NOT NULL AND privacy_policy_version IS NOT NULL)),
      CHECK (processing_state NOT IN ('sanitized', 'detecting', 'processed') OR privacy_state = 'approved'),
      CHECK (processing_state NOT IN ('received', 'sanitizing') OR privacy_state = 'pending'),
      CHECK (processing_state <> 'privacy_failed' OR privacy_state = 'failed'),
      CHECK ((error_code IS NOT NULL) = (processing_state IN ('privacy_failed', 'failed')))
    );
    CREATE INDEX photos_capture_point ON app.photos USING gist (capture_point);
    CREATE INDEX photos_raw_pending ON app.photos (raw_expires_at) WHERE raw_deleted_at IS NULL;
    """)
    isolate("photos")
    run("""
    -- O janitor age em todos os municípios, só em original já tratado ou perto do prazo.
    CREATE POLICY janitor_read ON app.photos FOR SELECT TO lupa_janitor
      USING (privacy_state = 'approved' OR created_at <= now() - interval '12 hours');
    CREATE POLICY janitor_expire ON app.photos FOR UPDATE TO lupa_janitor
      USING (raw_deleted_at IS NULL AND (privacy_state = 'approved' OR raw_expires_at <= now()))
      WITH CHECK (privacy_state = 'approved' OR raw_expires_at <= now());

    -- failed é terminal: worker atrasado não ressuscita foto vencida (ADR-0002 F-07).
    CREATE POLICY failed_is_final ON app.photos AS RESTRICTIVE FOR UPDATE
      TO lupa_worker_sanitizer, lupa_worker_detector USING (processing_state <> 'failed') WITH CHECK (true);

    -- A API grava raw_key e nunca mais o lê.
    GRANT INSERT, SELECT (tenant_id, id, shift_id, device_id, camera_profile_id, seq, captured_at, gps_at,
      capture_point, accuracy_m, heading_deg, heading_accuracy_deg, heading_source, speed_mps, fix_age_ms,
      width, height, sha256, raw_expires_at, raw_deleted_at, redacted_key, redacted_sha256,
      processing_state, privacy_state, privacy_policy_version, error_code, created_at)
      ON app.photos TO lupa_api;
    GRANT SELECT (tenant_id, id, shift_id, device_id, camera_profile_id, seq, captured_at, gps_at,
      capture_point, accuracy_m, heading_deg, heading_accuracy_deg, heading_source, speed_mps, fix_age_ms,
      width, height, redacted_key, redacted_sha256, processing_state, privacy_state, created_at),
      UPDATE (processing_state, error_code) ON app.photos TO lupa_worker_detector;
    GRANT SELECT, UPDATE (redacted_key, redacted_sha256, privacy_state, privacy_policy_version,
      processing_state, error_code) ON app.photos TO lupa_worker_sanitizer;
    GRANT SELECT (tenant_id, id, raw_key, created_at, raw_expires_at, raw_deleted_at, processing_state,
      privacy_state), UPDATE (raw_deleted_at, processing_state, privacy_state, error_code)
      ON app.photos TO lupa_janitor;
    """)


def downgrade() -> None:
    run("DROP TABLE app.photos;")
