"""Fila de tarefas: tabela, funções por tipo e leitura do janitor para achar órfãos."""
# ruff: noqa: S608  (só constantes deste arquivo entram no SQL)

from migrations.helpers import drop_owned_function, isolate, own_function, run

revision = "0006"
down_revision = "0005"

MAX_ATTEMPTS = 5
WORKERS = {"sanitize": "lupa_worker_sanitizer", "detect": "lupa_worker_detector"}
JANITOR_READ = """DROP POLICY janitor_read ON app.photos;
    CREATE POLICY janitor_read ON app.photos FOR SELECT TO lupa_janitor USING ({rule});"""


def functions(kind: str) -> dict[str, str]:
    """assinatura -> corpo. Uma função por tipo: dentro dela o papel corrente é o dono (ADR-0002 E-02)."""
    head = "LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp"
    # Só o dono do lease, no prazo e no contexto do município do job, mexe nele.
    held = f"""j.tenant_id = app.current_tenant() AND j.id = p_job AND j.job_type = '{kind}'
          AND j.state = 'running' AND j.lease_token = p_token AND j.lease_until > clock_timestamp()"""
    lost = "IF NOT FOUND THEN RAISE EXCEPTION 'lease_lost' USING ERRCODE = 'LA003'; END IF;"
    done = f"""UPDATE app.jobs j SET state = 'done', lease_token = NULL, lease_until = NULL, error_code = NULL
          WHERE {held}"""
    if kind == "sanitize":
        complete = "complete_sanitize_job(uuid, uuid, text)"
        complete_sql = f"""CREATE FUNCTION app.complete_sanitize_job(p_job uuid, p_token uuid, p_detect_version text)
          RETURNS void {head} AS $$ DECLARE v_tenant uuid; v_target uuid; BEGIN
          {done} RETURNING j.tenant_id, j.target_id INTO v_tenant, v_target;
          {lost}
          INSERT INTO app.jobs (tenant_id, job_type, target_id, input_version)
            VALUES (v_tenant, 'detect', v_target, p_detect_version) ON CONFLICT DO NOTHING;
        END $$"""
    else:
        complete = "complete_detect_job(uuid, uuid)"
        complete_sql = f"""CREATE FUNCTION app.complete_detect_job(p_job uuid, p_token uuid)
          RETURNS void {head} AS $$ BEGIN {done}; {lost} END $$"""
    return {
        # Job que esgotou as tentativas sem ninguém avisar (queda) volta uma última vez, já como failed e
        # sem token: na mesma transação, o worker leva a foto ao estado final. A fila não toca em photos.
        f"claim_{kind}_job(interval)": f"""CREATE FUNCTION app.claim_{kind}_job(p_lease interval)
          RETURNS TABLE (tenant_id uuid, job_id uuid, target_id uuid, input_version text, state text,
            attempts int, lease_token uuid, lease_until timestamptz)
          {head} AS $$ DECLARE v app.jobs; v_now timestamptz := clock_timestamp(); BEGIN
          IF p_lease IS NULL OR p_lease NOT BETWEEN interval '1 second' AND interval '1 hour' THEN
            RAISE EXCEPTION 'lease_invalid' USING ERRCODE = '22023';
          END IF;
          SELECT * INTO v FROM app.jobs q WHERE q.job_type = '{kind}'
              AND ((q.state = 'pending' AND q.next_run_at <= v_now)
                OR (q.state = 'running' AND q.lease_until <= v_now))
            ORDER BY q.next_run_at LIMIT 1 FOR UPDATE SKIP LOCKED;
          IF NOT FOUND THEN RETURN; END IF;
          IF v.attempts < {MAX_ATTEMPTS} THEN
            RETURN QUERY UPDATE app.jobs j SET state = 'running', attempts = j.attempts + 1, error_code = NULL,
                lease_token = gen_random_uuid(), lease_until = v_now + p_lease
              WHERE j.tenant_id = v.tenant_id AND j.id = v.id
              RETURNING j.tenant_id, j.id, j.target_id, j.input_version, j.state, j.attempts, j.lease_token,
                j.lease_until;
          ELSE
            RETURN QUERY UPDATE app.jobs j SET state = 'failed', error_code = 'lease_expired',
                lease_token = NULL, lease_until = NULL
              WHERE j.tenant_id = v.tenant_id AND j.id = v.id
              RETURNING j.tenant_id, j.id, j.target_id, j.input_version, j.state, j.attempts, j.lease_token,
                j.lease_until;
          END IF;
        END $$""",
        complete: complete_sql,
        # Espera de 30 s, 1, 2 e 4 min entre as tentativas. Devolve o estado: em failed, o worker grava a
        # falha da foto na mesma transação.
        f"fail_{kind}_job(uuid, uuid, text, boolean)": f"""
          CREATE FUNCTION app.fail_{kind}_job(p_job uuid, p_token uuid, p_code text, p_retryable boolean)
          RETURNS text {head} AS $$ DECLARE v_state text; BEGIN
          UPDATE app.jobs j SET
              state = CASE WHEN p_retryable AND j.attempts < {MAX_ATTEMPTS} THEN 'pending' ELSE 'failed' END,
              next_run_at = clock_timestamp() + interval '30 seconds' * power(2, j.attempts - 1),
              error_code = p_code, lease_token = NULL, lease_until = NULL
            WHERE {held} RETURNING j.state INTO v_state;
          {lost}
          RETURN v_state;
        END $$""",
    }


def upgrade() -> None:
    run(f"""
    CREATE TABLE app.jobs (
      tenant_id uuid NOT NULL REFERENCES app.municipalities (id),
      id uuid NOT NULL DEFAULT gen_random_uuid(),
      job_type text NOT NULL CHECK (job_type IN ('sanitize', 'detect')),
      target_id uuid NOT NULL,
      input_version text NOT NULL CHECK (input_version <> '' AND length(input_version) <= 64),
      state text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending', 'running', 'done', 'failed')),
      attempts int NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND {MAX_ATTEMPTS}),
      next_run_at timestamptz NOT NULL DEFAULT now(),
      lease_until timestamptz,
      lease_token uuid,
      -- Só código: mensagem de erro poderia trazer dado da imagem ou de outro município.
      error_code text CHECK (error_code ~ '^[a-z_]{{1,64}}$'),
      created_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY (tenant_id, id),
      UNIQUE (tenant_id, job_type, target_id, input_version),
      CHECK ((state = 'running') = (lease_token IS NOT NULL)),
      CHECK ((lease_token IS NULL) = (lease_until IS NULL)),
      CHECK (state <> 'failed' OR error_code IS NOT NULL)
    );
    CREATE INDEX jobs_open ON app.jobs (job_type, next_run_at) WHERE state IN ('pending', 'running');
    CREATE INDEX photos_raw_key ON app.photos (raw_key) WHERE raw_deleted_at IS NULL;
    """)
    isolate("jobs")
    run(f"""
    CREATE POLICY queue_read ON app.jobs FOR SELECT TO lupa_queue USING (true);
    CREATE POLICY queue_lease ON app.jobs FOR UPDATE TO lupa_queue USING (true) WITH CHECK (true);
    CREATE POLICY queue_next ON app.jobs FOR INSERT TO lupa_queue
      WITH CHECK (job_type = 'detect' AND state = 'pending');
    CREATE POLICY api_only_sanitize ON app.jobs AS RESTRICTIVE FOR INSERT TO lupa_api
      WITH CHECK (job_type = 'sanitize');
    GRANT SELECT, INSERT (tenant_id, job_type, target_id, input_version),
      UPDATE (state, attempts, next_run_at, lease_until, lease_token, error_code) ON app.jobs TO lupa_queue;
    GRANT INSERT (tenant_id, job_type, target_id, input_version) ON app.jobs TO lupa_api;
    GRANT SELECT (tenant_id, id, job_type, target_id, input_version, state, attempts, next_run_at, lease_until,
      error_code, created_at) ON app.jobs TO lupa_worker_sanitizer, lupa_worker_detector;

    -- Para não apagar como órfão o original de uma foto recente, o janitor precisa ver que ela existe.
    -- Só as colunas que já lia; a política de UPDATE não muda.
    {JANITOR_READ.format(rule="true")}
    """)
    for kind, worker in WORKERS.items():
        for signature, sql in functions(kind).items():
            run(sql)
            own_function(signature, "lupa_queue", worker)


def downgrade() -> None:
    for kind in WORKERS:
        for signature in functions(kind):
            drop_owned_function(signature, "lupa_queue")
    old = "privacy_state = 'approved' OR created_at <= now() - interval '12 hours'"
    run(f"""
    {JANITOR_READ.format(rule=old)}
    DROP INDEX app.photos_raw_key;
    DROP TABLE app.jobs;
    """)
