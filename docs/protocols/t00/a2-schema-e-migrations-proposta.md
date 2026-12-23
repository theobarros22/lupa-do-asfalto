# Lupa do Asfalto — proposta de schema, migrations e testes de contrato

- **Tarefa:** T00, preparação de T01/T03/T06
- **Agente:** A2 — API/Dados
- **Status:** PROPOSTA, não congelada. Gate 0 pendente.
- **Versão:** 1.0.0-proposta.2, revisada conforme o [ADR-0002](../../adr/ADR-0002-decisoes-de-contrato-para-t01.md), incluídas as seções 7 e 8
- **Data:** 2026-12-22
- **Commit base:** e9dce5d (a versão anterior partiu de bad80f6)

Este documento é especificação. Não contém migration executável nem código de produto. Acompanha `a2-openapi-v1-proposta.yaml`. O que vem do R1 está citado pela seção; o que é sugestão do A2 está marcado **[P]**. O congelamento é do integrador, no T01.

O ADR-0002 prevalece sobre este documento; dentro dele, a §8 prevalece sobre a §7, e a §7 sobre as demais. "ADR D-xx", "E-xx" e "F-xx" são decisões do ADR; "D-xx" sem prefixo é a numeração própria da §9. Todo limite numérico sem fonte citada é proposta.

## 1. Convenções (R1 §3)

- Toda tabela de domínio: `tenant_id uuid NOT NULL`, `id uuid`, `created_at timestamptz NOT NULL DEFAULT now()`. **[P]** PK composta `(tenant_id, id)`; o R1 pede `UNIQUE (tenant_id, id)` e FKs compostas, e a PK composta entrega os dois.
- Toda FK entre tabelas de domínio é composta: `(tenant_id, x_id) REFERENCES x (tenant_id, id)`. Pai e filho de municípios diferentes não se ligam.
- Datas em `timestamptz`; pontos em `geography(Point,4326)` (longitude, latitude); distâncias em metros.
- **[P]** Domínios fechados como `text` + `CHECK (col IN (...))`, e não `ENUM` nativo, para que downgrade de migration seja simples (R1 §5 pede migrations reversíveis quando possível).
- **[P]** Valores finitos: os tipos de ponto flutuante aceitam `NaN` e `Infinity`, e o PostgreSQL ordena `NaN` acima de todos os valores, de modo que `NaN >= 0` é verdadeiro e uma faixa só com limite inferior não o barra. Toda coluna numérica de medida leva `CHECK (col > '-Infinity' AND col < 'Infinity')` além da faixa; o limite superior exclui também `NaN`. Abaixo isso aparece como "finito".

## 2. Tabelas

As tabelas do R1 §3 e as cinco que o ADR-0002 acrescenta: `device_enrollment_codes`, `occurrence_photo_links`, `review_items`, `review_candidates` e `review_item_detections`. Colunas que nem o R1 nem o ADR listam estão marcadas **[P]**.

### 2.1 Cadastro

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `municipalities` | `id uuid`, `name text`, `timezone text`, `settings jsonb`, `active boolean`, `created_at` | PK `(id)`. É o próprio tenant: não tem `tenant_id`. `timezone` não vazio. |
| `departments` | `tenant_id`, `id`, `name text`, `type text`, `created_at` | PK `(tenant_id,id)`; FK `tenant_id → municipalities(id)`; **[P]** `UNIQUE (tenant_id,name)`. |
| `memberships` | `tenant_id`, `user_id uuid`, `department_id uuid NULL`, `role text`, `active boolean`, `created_at` | FK `(tenant_id,department_id) → departments`; `role IN ('municipal_admin','reviewer','field_operator','auditor')` (R1 §5); **índice único em `(user_id) WHERE active`**, global: um vínculo ativo por usuário (ADR D-16, item 5). Substitui o "unique por atribuição" do R1. `user_id` é o `sub` do provedor de identidade, sem FK. |
| `camera_profiles` | `tenant_id`, `id`, `version text`, `orientation text`, `intrinsics jsonb` (FOV; **[P]** `fx`, `fy`, `cx`, `cy`, distorção), **[P]** `calibration jsonb` (roll, desvio de guinada, faixa calibrada e sigmas pedidos pelo A4; chaves fecham no T05), `mounting_height_m real`, `pitch_deg real`, `resolution_w int`, `resolution_h int`, `calibration_report_hash text`, `created_at`; **[P]** `code text` | PK `(tenant_id,id)`; altura finita e > 0; resolução > 0; **[P]** `UNIQUE (tenant_id,code,version)` (ver I-05). |
| `devices` | `tenant_id`, `id`, `public_id text`, `key_hash bytea`, `camera_profile_id uuid NULL`, `last_seen_at`, `revoked_at`, `created_at` | PK `(tenant_id,id)`; `UNIQUE (public_id)` global (o login do aparelho precede o tenant); FK `(tenant_id,camera_profile_id) → camera_profiles`. A chave é aleatória de 256 bits (**[P]**), por isso basta SHA-256: a busca por hash precisa ser determinística. |
| `device_enrollment_codes` | `tenant_id`, `id`, `code_hash bytea`, `expires_at`, `used_at NULL`, `used_by_device_id uuid NULL`, `created_by uuid`, `created_at`; **[P]** `camera_profile_id uuid NULL` | PK `(tenant_id,id)`; `UNIQUE (code_hash)` global (o código precede o tenant); FKs `(tenant_id,used_by_device_id) → devices` e `(tenant_id,camera_profile_id) → camera_profiles`; `octet_length(code_hash) = 32`; `used_by_device_id IS NULL OR used_at IS NOT NULL`; **[P]** `expires_at <= created_at + interval '15 minutes'`. O código em claro nunca é gravado. |
| `shifts` | `tenant_id`, `id` (UUID local do app), `device_id`, `started_at`, `ended_at NULL`, `state text`, `route_id uuid NULL`, `app_version text`, `discard_counts jsonb NULL`, `created_at`; **[P]** `camera_profile_id uuid` | PK `(tenant_id,id)`; `UNIQUE (tenant_id,id,device_id)` para servir de alvo à FK de `photos`; FK `(tenant_id,device_id) → devices`; **[P]** `state IN ('open','closed')`; `ended_at IS NULL OR ended_at >= started_at`; `discard_counts` nulo com o turno aberto e, depois, com as oito chaves do ADR D-11 e E-09 e inteiros >= 0 (validado na API). FK `(tenant_id,camera_profile_id) → camera_profiles`: `POST /v1/shifts` recebe o perfil e o R1 não tinha onde gravá-lo. `route_id` sem FK (ver I-07). |

### 2.2 Fotos e fila

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `photos` | `tenant_id`, `id` (UUID do app), `shift_id`, `device_id`, `seq int`, `captured_at`, `gps_at`, `capture_point geography(Point,4326)`, `accuracy_m real`, `heading_deg real NULL`, `speed_mps real NULL`, `camera_profile_id`, `width int`, `height int`, `sha256 bytea`, `raw_key text NULL`, `redacted_key text NULL`, `redacted_sha256 bytea NULL`, `processing_state text`, `raw_expires_at`, `raw_deleted_at NULL`, `created_at`; do ADR: `privacy_state text`, `privacy_policy_version text NULL`, `fix_age_ms int NULL`, `heading_accuracy_deg real NULL`, `heading_source text NULL`; **[P]** `error_code text NULL` | PK `(tenant_id,id)`; `UNIQUE (tenant_id,shift_id,seq)`; FK `(tenant_id,shift_id,device_id) → shifts (tenant_id,id,device_id)` (o dispositivo pertence ao turno e ao tenant); FK `(tenant_id,camera_profile_id) → camera_profiles`. Ver constraints abaixo. |
| `jobs` | `tenant_id`, `id`, `job_type text`, `target_id uuid`, `input_version text`, `state text`, `attempts int`, `next_run_at`, `lease_until NULL`, `lease_token uuid NULL`, `error_code text NULL`, `created_at` | PK `(tenant_id,id)`; `UNIQUE (tenant_id,job_type,target_id,input_version)`; `job_type IN ('sanitize','detect')`: exclusão do original e reconciliação são varreduras do `lupa_janitor`, fora da fila (ADR F-02); **[P]** `state IN ('pending','running','done','failed')`; `attempts >= 0`; `(state='running') = (lease_token IS NOT NULL AND lease_until IS NOT NULL)`. `target_id` é polimórfico, sem FK. |

Constraints de `photos`:

- `seq >= 0`; `width > 0`, `height > 0`; **[P]** `width::bigint * height <= 12000000` (12 MP do R1 §3; decidir se fica no banco ou só na API).
- Latitude em [-90, 90] e longitude em [-180, 180]: `ST_Y(capture_point::geometry) BETWEEN -90 AND 90`, idem `ST_X` em ±180. A API valida antes; o CHECK protege contra escrita direta.
- `accuracy_m` finito e >= 0; `speed_mps` nulo ou finito e >= 0; `heading_deg` nulo ou finito e `>= 0 AND < 360`.
- `octet_length(sha256) = 32`; `redacted_sha256` nulo ou com 32 bytes.
- `processing_state IN ('received','sanitizing','sanitized','detecting','processed','privacy_failed','failed')`.
- Coerência com o estado: em `sanitized`, `detecting` e `processed`, `redacted_key` e `redacted_sha256` são NOT NULL; em `privacy_failed`, `redacted_key IS NULL`; `error_code` NOT NULL se e somente se o estado é `privacy_failed` ou `failed`.
- `raw_deleted_at IS NULL OR raw_key IS NOT NULL`; `raw_expires_at > created_at` e `raw_expires_at <= created_at + interval '24 hours'` (ADR §5).
- `privacy_state IN ('pending','approved','failed')`, padrão `pending`. `redacted_key IS NULL OR privacy_state = 'approved'` (ADR §4). `privacy_state <> 'approved' OR privacy_policy_version IS NOT NULL`. Em `privacy_failed`, `privacy_state = 'failed'`.
- `error_code IN ('raw_expired','sanitize_error','detect_error')` (ADR F-07). `failed` é terminal e sempre traz código; **[P]** `privacy_failed` usa `sanitize_error`.
- `fix_age_ms` nulo ou em [0,2000] (ADR E-10); `heading_accuracy_deg` nulo ou finito em [0,180]; `heading_source` nulo ou `IN ('gnss','bussola')`. Sem heading, `heading_deg` é nulo, nunca 0 (ADR D-12).

### 2.3 Modelos e detecções

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `model_versions` | `id uuid`, `task text`, `artifact_digest text`, `data_manifest_digest text`, `config_hash text`, `license_ref text`, `metrics jsonb`, `approved_at NULL`, `active boolean`, `created_at` | PK `(id)`. Global, sem `tenant_id` (ver I-01). `UNIQUE (task, artifact_digest, config_hash)`; `NOT active OR approved_at IS NOT NULL`; **[P]** no máximo um ativo por tarefa: índice único parcial em `(task) WHERE active`. |
| `detections` | `tenant_id`, `id`, `photo_id`, `model_version_id`, `run_id uuid`, `ordinal int` (**[P]**, ver I-09), `class_code text`, `bbox_x_min`, `bbox_y_min`, `bbox_x_max`, `bbox_y_max` (`real`), `confidence real`, `candidate_point geography(Point,4326)`, `uncertainty_m real NULL`, `position_method text`, `quality_flags text[]`, `created_at` | PK `(tenant_id,id)`; FK `(tenant_id,photo_id) → photos`; FK `model_version_id → model_versions(id)`; `UNIQUE (tenant_id,run_id,ordinal)`; `UNIQUE (tenant_id,id,photo_id)`, alvo da FK de `review_items`. Imutável: sem `UPDATE`/`DELETE` para os papéis de aplicação. |

Constraints de `detections`: cada coordenada de caixa finita e em [0,1]; `bbox_x_min < bbox_x_max`; `bbox_y_min < bbox_y_max`; `confidence` finita e em [0,1]; `uncertainty_m` nula ou finita e >= 0; `ordinal >= 0`; `class_code IN ('buraco','descarte_irregular')` (ADR D-01); `position_method IN ('ground_plane_v0','capture_point','manual')` (ADR D-03; uma detecção nunca nasce `manual`); `quality_flags` contido na lista `QualityFlag` do YAML (**[P]**, levantada pelo A4). `candidate_point` deixa de ser nulo: sem projeção, vale a posição de captura com `capture_point`. **[P]** `run_id` é o `jobs.id` do job `detect`: execução concluída com zero detecções é o job `done` sem linhas em `detections` com esse `run_id`. **[P]** quatro colunas em vez de uma coluna `bbox` para que os CHECKs sejam simples.

### 2.4 Ocorrências

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `occurrences` | `tenant_id`, `id`, `department_id NULL`, `type text`, `status text`, `estimate_point geography(Point,4326)`, `uncertainty_m real NULL`, `position_method text`, `priority smallint`, `priority_factors jsonb`, `priority_version text`, `version int`, `first_seen_at`, `last_seen_at`, `assigned_to uuid NULL`, `created_at` | PK `(tenant_id,id)`; FK `(tenant_id,department_id) → departments`; `type` e `position_method` com as listas de `detections`; `priority_factors` guarda, por fator, `{value, known}` e, à parte, `reference_at` (ADR D-04), validado na API e no detector; `status IN ('candidate','confirmed','assigned','in_progress','repair_reported','verified_closed','rejected','reopened')`; `priority BETWEEN 0 AND 100`; `version >= 1`; `last_seen_at >= first_seen_at`; `uncertainty_m` nula ou finita e >= 0; faixas de lat/lon como em `photos`. `assigned_to` sem FK (ver I-08). **[P]** gatilho `BEFORE UPDATE OF estimate_point, uncertainty_m, position_method`: se o papel é o detector e o ponto é ou passaria a ser `manual`, a transação falha (ADR F-06). |
| `occurrence_observations` | `tenant_id`, `occurrence_id`, `detection_id`, `link_type text`, `linked_at`, `actor text`, `created_at` | PK `(tenant_id,occurrence_id,detection_id)`; **`UNIQUE (tenant_id,detection_id)`** (ADR §2): `unir` e `separar` atualizam `occurrence_id` do vínculo; o histórico fica nos eventos. FKs compostas para `occurrences` e `detections`. `link_type IN ('observacao','historica','reabertura')`. Exige detecção. |
| `occurrence_photo_links` | `tenant_id`, `occurrence_id`, `photo_id`, `link_type text`, `linked_at`, `run_id uuid`, `model_version_id uuid` (ADR E-13, ambos NOT NULL) | Foto posterior sem detecção (ADR D-07). **[P]** PK `(tenant_id,occurrence_id,photo_id,link_type)`; FKs compostas para `occurrences` e `photos`; `link_type IN ('verificacao')`. |
| `review_items` | `tenant_id`, `id`, `kind text`, `photo_id`, `detection_id uuid NULL`, `occurrence_id uuid NULL`, `reason text`, `state text`, `last_seen_at`, `detection_count int`, `created_at`; **[P]** `rule_version text`, `radius_m real`, `resolution text NULL`, `resolution_reason text NULL`, `resolved_occurrence_id uuid NULL`, `resolved_by uuid NULL`, `resolved_at NULL`, `client_request_id uuid NULL` | PK `(tenant_id,id)`; `kind IN ('associacao','reabertura','verificacao')` (ADR E-12). **Índice único parcial `(tenant_id,occurrence_id,kind) WHERE state='open'`** (ADR E-15 e F-05); com várias candidatas `occurrence_id` é nulo e não há unificação. `kind='verificacao' OR detection_id IS NOT NULL`; `kind='associacao' OR occurrence_id IS NOT NULL`. FKs compostas para `photos` e `occurrences`, e `(tenant_id,detection_id,photo_id) → detections (tenant_id,id,photo_id)`. `reason` na lista `ReviewReason` do YAML; `state IN ('open','resolved')`; `resolution IN ('vincular','criar_ocorrencia','descartar','reabrir','verificar','pedir_retorno')`; `(state='resolved') = (resolution, resolved_by e resolved_at NOT NULL)`; `UNIQUE (tenant_id,client_request_id)` parcial. |
| `review_item_detections` | `tenant_id`, `review_id`, `detection_id`, `created_at` | Detecções que chegam com a pendência aberta; a primeira fica em `review_items` (ADR F-05). PK `(tenant_id,review_id,detection_id)`; **[P]** `UNIQUE (tenant_id,detection_id)`; FKs compostas para `review_items` e `detections`. |
| `review_candidates` | `tenant_id`, `review_id`, `occurrence_id`; **[P]** `distance_m real` | PK `(tenant_id,review_id,occurrence_id)`; FKs compostas para `review_items` e `occurrences` (ADR D-08). Toda pendência tem ao menos uma candidata, garantido na transação da associação. |
| `occurrence_events` | `tenant_id`, `id`, `occurrence_id`, `event_type text`, `actor_user_id uuid NULL`, `actor_device_id uuid NULL`, `actor_worker text NULL`, `before_json jsonb`, `after_json jsonb`, `reason text`, `client_request_id uuid NULL`, `version int`, `timestamp timestamptz` | PK `(tenant_id,id)`; FK `(tenant_id,occurrence_id) → occurrences`; `UNIQUE (tenant_id,occurrence_id,version)` (versão única por ocorrência); **[P]** `UNIQUE (tenant_id,occurrence_id,client_request_id)` parcial onde não nulo (idempotência do evento humano; a correlação de log fica em `audit_events.request_id`); exatamente um ator preenchido (`num_nonnulls(...) = 1`). Append-only. Os instantes de reparo, verificação e reabertura são o `timestamp` do último evento da ação (ADR D-09), sem coluna em `occurrences`. |
| `audit_events` | `tenant_id`, `id`, `actor_type text`, `actor_id text`, `action text`, `object_type text`, `object_id text`, `request_id text`, `occurred_at`, `outcome text` | PK `(tenant_id,id)`; `actor_type IN ('user','device','worker','support')`; **[P]** `outcome IN ('allowed','denied','error')`. Append-only. |

### 2.5 Índices

| Índice | Origem |
|---|---|
| GiST em `photos.capture_point`, `detections.candidate_point`, `occurrences.estimate_point` | R1 §3 |
| `occurrences (tenant_id, type, status, last_seen_at)` | R1 §3 |
| `jobs (state, next_run_at)` | R1 §3; **[P]** parcial `WHERE state IN ('pending','running')` |
| `occurrence_events (tenant_id, occurrence_id, version)` | R1 §3; é o próprio UNIQUE |
| `photos (tenant_id, shift_id, seq)` | R1 §3; é o próprio UNIQUE |
| `photos (raw_expires_at) WHERE raw_deleted_at IS NULL AND raw_key IS NOT NULL` | **[P]** varredura de expiração do original (R1 §5, 24 h) |
| `occurrence_observations (tenant_id, occurrence_id)` e `occurrence_events (tenant_id, occurrence_id, event_type, version)` | O primeiro já é o prefixo da PK; o segundo é **[P]**, para derivar os instantes do ADR D-09 |
| `review_items (tenant_id, state, created_at, id)` | **[P]** cursor de `GET /v1/reviews` |
| `review_candidates (tenant_id, occurrence_id)` e `occurrence_photo_links (tenant_id, photo_id)` | **[P]** checagem de vínculo na rota de evidência |
| `occurrences (tenant_id, last_seen_at, id)` | **[P]** ordenação estável do cursor de `GET /v1/occurrences` |

## 3. Isolamento por tenant

1. **RLS em toda tabela de domínio**, com `ENABLE` e `FORCE ROW LEVEL SECURITY`, criada na mesma migration da tabela (R1 R8: "desde a primeira migração"). Política normal de cada tabela: `USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)` e o mesmo predicado em `WITH CHECK`. Sem a variável definida, ou com ela vazia depois de um `SET LOCAL` anterior na mesma conexão, a comparação resulta em NULL e nenhuma linha é visível: o padrão é fechado.
2. **Contexto por transação.** A API resolve o tenant pela identidade autenticada (token de dispositivo ou membership ativa) e executa `SET LOCAL app.tenant_id` dentro da transação. O cliente nunca informa tenant.
3. **Papéis de banco.** Todos `NOLOGIN`, exceto o de migration; cada processo conecta com um usuário próprio, membro de um único papel de aplicação. Nenhum é `SUPERUSER` nem `BYPASSRLS`.

| Papel | Uso |
|---|---|
| `lupa_migrator` | DDL, com `CREATEROLE`; dono das tabelas, também sujeito à RLS por causa do `FORCE`. Não atende requisições. |
| `lupa_api` | Processo da API. |
| `lupa_worker_sanitizer` | Processo sanitizador. Único que lê o original. |
| `lupa_worker_detector` | Processo detector. |
| `lupa_janitor` | Processo agendado próprio: apaga o original anonimizado ou vencido e registra (ADR E-04 e F-02). No storage, só apaga na quarentena; não lê. Atua em todos os municípios, sem contexto. |
| `lupa_queue` | Só dono das funções da fila (ADR D-16, item 2, e E-02). |
| `lupa_resolver` | Só dono das funções de resolução de identidade (ADR D-16, item 3). |

   Ninguém é membro de `lupa_queue` nem de `lupa_resolver`. Única exceção: `lupa_migrator`, com `ADMIN`, `INHERIT FALSE` e `SET FALSE`, que o PostgreSQL 16 cria sozinho (ADR E-03 e F-03).
4. **Políticas.** A normal é `TO lupa_api, lupa_worker_sanitizer, lupa_worker_detector`, nunca `TO PUBLIC`. As que atravessam municípios são nominais:

| Tabela | Papel | Política |
|---|---|---|
| `jobs` | `lupa_queue` | `SELECT` e `UPDATE` sem restrição de linha; `INSERT` com `WITH CHECK (job_type = 'detect' AND state = 'pending')` |
| `devices`, `memberships`, `device_enrollment_codes` | `lupa_resolver` | `SELECT` |
| `device_enrollment_codes` | `lupa_resolver` | `UPDATE` com `USING (used_at IS NULL) WITH CHECK (used_at IS NOT NULL)` (ADR E-01 e F-01) |
| `photos` | `lupa_janitor` | `SELECT` com `privacy_state = 'approved' OR created_at <= now() - interval '12 hours'`; `UPDATE` com `USING (raw_deleted_at IS NULL AND (privacy_state = 'approved' OR raw_expires_at <= now()))`. O vencimento usa o relógio do banco. |

5. **Storage** espelha a separação (R1 §5): chaves aleatórias com prefixo por tenant; só a credencial do sanitizador lê o bucket de quarentena; a API só assina URL do bucket tratado.
6. **`model_versions`** é global e somente leitura para os papéis de aplicação. `municipalities` usa a mesma política com `id` no lugar de `tenant_id`: cada um só vê o próprio município.
7. **Dois processos de worker e o janitor** (ADR §5 e E-04), com credenciais de banco e de storage distintas e sem rede de saída além de banco e storage; o janitor também envia o sinal de vida ao monitor externo.

### 3.1 Funções `SECURITY DEFINER`

São nove, em lista fechada. Todas fixam `search_path = pg_catalog, pg_temp`, qualificam os objetos com o schema e têm `EXECUTE` revogado de `PUBLIC`.

| Função | Dono | Quem executa | Entrada → saída |
|---|---|---|---|
| `claim_sanitize_job(lease)`, `claim_detect_job(lease)` | `lupa_queue` | cada uma, só o seu worker | Reserva com `FOR UPDATE SKIP LOCKED` um job do tipo, pendente ou com lease vencido, e devolve no máximo uma linha: `tenant_id`, `job_id`, `job_type`, `target_id`, `lease_token`, `attempts`. |
| `complete_sanitize_job(job, token, detect_version)` | `lupa_queue` | sanitizador | Conclui e cria o job `detect`, na mesma transação (ADR F-02). |
| `complete_detect_job(job, token)` | `lupa_queue` | detector | Conclui. |
| `fail_sanitize_job` e `fail_detect_job` `(job, token, code, retryable)` | `lupa_queue` | cada uma, só o seu worker | Volta a `pending` com espera crescente ou vai a `failed` na quinta tentativa; devolve o estado. |
| `resolve_device(public_id, key_hash)` | `lupa_resolver` | `lupa_api` | `tenant_id`, `device_id`, `revoked`. Zero linhas: `credential_invalid`; `revoked`: `device_revoked`. |
| `resolve_membership(user_id)` | `lupa_resolver` | `lupa_api` | `tenant_id`, `role`, `department_id` do vínculo ativo; o índice único garante no máximo um. Zero linhas: `no_membership`. |
| `consume_enrollment_code(code_hash)` | `lupa_resolver` | `lupa_api` | `UPDATE ... SET used_at = now() WHERE ... used_at IS NULL AND expires_at > now() RETURNING tenant_id, id, camera_profile_id`, em um único comando. Sem linha, lança `code_invalid`, que a API traduz em 401 `credential_invalid` (ADR E-01). |

Depois de `resolve_*`, `consume_*` ou `claim_*`, o processo executa `SET LOCAL app.tenant_id` com o município devolvido e segue sob a política normal. O cadastro consome o código, insere o dispositivo e grava `used_by_device_id` na mesma transação: se algo falha, o `ROLLBACK` devolve o código. O token do dispositivo é assinado pela API e já traz município e dispositivo; a API confere `revoked_at` a cada requisição, dentro do contexto (ADR E-05).

Como as funções da fila enxergam todos os municípios, `complete_*` e `fail_*` conferem `lease_token`, tipo e `app.tenant_id`; sem linha, lançam `lease_lost` e a transação do worker é desfeita, inclusive a gravação do resultado. Nenhum worker escreve direto em `jobs` nem lê `lease_token`. `lupa_queue` não lê `photos`: quem garante que não há job `detect` para foto não aprovada é o sanitizador, que só chama `complete_sanitize_job` na transação que aprovou, e o detector, que confere `privacy_state` antes de abrir a imagem.

**Alerta de 12 h** (ADR F-08): o janitor envia a cada execução um sinal de vida com a contagem de originais com mais de 12 h; o monitor externo alerta se a contagem não for zero ou se o sinal faltar. A escolha do monitor é do T08.

### 3.2 Matriz de privilégios

S = `SELECT`, I = `INSERT`, U = `UPDATE`; entre parênteses, só as colunas citadas. Vazio é sem privilégio. **Nenhum papel de aplicação tem `DELETE` ou `TRUNCATE`.** A RLS vale por cima de tudo.

| Tabela | `lupa_api` | `lupa_worker_sanitizer` | `lupa_worker_detector` | `lupa_queue` | `lupa_resolver` | `lupa_janitor` |
|---|---|---|---|---|---|---|
| `municipalities` | S | | S (`id`, `settings`) | | | |
| `departments` | S | | | | | |
| `memberships` | S | | | | S | |
| `camera_profiles` | S | | S | | | |
| `devices` | S exceto `key_hash`; I; U (`last_seen_at`, `revoked_at`) | | | | S | |
| `device_enrollment_codes` | S exceto `code_hash`; I; U (`used_by_device_id`) | | | | S; U (`used_at`) | |
| `shifts` | S; I; U (`state`, `ended_at`, `discard_counts`) | | S | | | |
| `photos` | S exceto `raw_key`; I | S; U (`redacted_key`, `redacted_sha256`, `privacy_state`, `privacy_policy_version`, `processing_state`, `error_code`) | S exceto `raw_key`; U (`processing_state`, `error_code`) | | | S (`tenant_id`, `id`, `raw_key`, `created_at`, `raw_expires_at`, `raw_deleted_at`, `processing_state`, `privacy_state`); U (`raw_deleted_at`, `processing_state`, `privacy_state`, `error_code`) |
| `jobs` | I | S exceto `lease_token` | S exceto `lease_token` | S; U (`state`, `attempts`, `next_run_at`, `lease_until`, `lease_token`, `error_code`); I (`tenant_id`, `job_type`, `target_id`, `input_version`) | | |
| `model_versions` | S | | S | | | |
| `detections` | S | | S; I | | | |
| `occurrences` | S; I; U (`department_id`, `type`, `status`, `estimate_point`, `uncertainty_m`, `position_method`, `priority*`, `version`, `assigned_to`, `first_seen_at`, `last_seen_at`) | | S; I; U (`estimate_point`, `uncertainty_m`, `position_method`, `priority*`, `version`, `last_seen_at`) | | | |
| `occurrence_observations` | S; I; U (`occurrence_id`, `link_type`, `linked_at`, `actor`) | | S; I | | | |
| `occurrence_photo_links` | S | | S; I | | | |
| `review_items` | S; U (`state`, `resolution`, `resolution_reason`, `resolved_*`, `client_request_id`) | | S; I; U (`last_seen_at`, `detection_count`) | | | |
| `review_candidates` | S | | S; I | | | |
| `review_item_detections` | S | | S; I | | | |
| `occurrence_events` | S; I | | S (`tenant_id`, `occurrence_id`, `event_type`, `version`, `timestamp`); I | | | |
| `audit_events` | S; I | I | I | | | |

- O detector só altera as colunas da associação (ADR E-06), e as do ponto não quando ele é `manual` (ADR F-06). Duas políticas `AS RESTRICTIVE FOR INSERT` **[P]**: ocorrência só nasce `candidate`, e evento do detector não pode ter `actor_user_id`.
- O detector lê de `occurrence_events` só tipo, versão e data (ADR F-06), sem motivo nem autor. `tenant_id` e `occurrence_id` entram porque o filtro precisa deles.
- `lupa_queue` tem `INSERT` em `jobs`: a F-02 manda a conclusão criar o job `detect`, mas a lista de privilégios dela só fala em alterar colunas (§3.3).
- `lupa_janitor` lê `raw_key`, que é o nome do objeto, para poder apagá-lo. Não lê os bytes.
- A API grava `raw_key` no `INSERT` e não consegue lê-lo depois. Por isso a query não pode usar `RETURNING *`.
- A API assina URLs com `redacted_key`, que não sai em nenhuma resposta.
- Expurgo por retenção (R1 §5) exigiria `DELETE`, que ninguém tem. Fica para o T08 (D-10).

### 3.3 Prova do desenho em PostgreSQL real

Executada em 2026-12-22, fora do repositório, em cluster descartável: PostgreSQL 16.16 e PostGIS 3.4, usuários de conexão reais, dono das tabelas sem superusuário, dois municípios com o mesmo UUID de foto. Usou 14 tabelas mínimas, não o schema completo. As 92 verificações passaram; as que provam uma falha do desenho literal esperam o erro. Prova o mecanismo, não substitui os testes do T01.

| O que foi testado | Resultado |
|---|---|
| Função de claim com dono `lupa_migrator` (desenho anterior, A2-1), na primeira rodada | 0 linhas: o defeito era real |
| `claim_sanitize_job` por dois workers simultâneos | Um job de A e um de B, sem repetição; terceira chamada vazia |
| Cada worker na função do outro; worker com `INSERT`, `UPDATE` ou leitura de `lease_token` em `jobs` | `42501` |
| Conclusão com token errado, repetida, no contexto de outro município ou pelo outro worker | `lease_lost` |
| Papéis de aplicação e dono da tabela sem contexto | 0 linhas |
| Contexto depois do `COMMIT` na mesma conexão | Some; a variável vira texto vazio, tratado por `nullif` |
| `INSERT` em B e `UPDATE` movendo linha para B, no contexto de A | `42501 new row violates row-level security policy for table "occurrences"` |
| `resolve_device` e `resolve_membership` sem contexto | Uma linha; chave errada, 0 linhas |
| Código de cadastro | 6 consumos simultâneos, 1 vence; código usado não reabre; falha no cadastro devolve o código |
| **F-02 ao pé da letra** (só `UPDATE` para `lupa_queue`) | **Falha:** `42501 permission denied for table jobs`; a aprovação da foto é desfeita junto. Só com `INSERT`, sem política: `new row violates row-level security policy for table "jobs"`. Com os dois, passa |
| Quatro detecções simultâneas sobre a mesma ocorrência | 1 pendência aberta, `detection_count` 4, 3 linhas em `review_item_detections` |
| Detector em ponto `manual` | `manual_point_protected`; `last_seen_at` e `version` seguem atualizáveis |
| Janitor | Vê os dois municípios; apaga logo o original aprovado; `received → failed` com `raw_expired`; não adia vencimento, não marca foto no prazo, não lê posição nem fila. Sanitizador atrasado não aprova |
| Membros de `lupa_queue` e `lupa_resolver` ao final | Só `lupa_migrator`, `INHERIT FALSE, SET FALSE` |

Condições para a migration:

1. **Troca de dono da função.** Sem `SET`, falha com `must be able to SET ROLE "lupa_queue"`. O migrator concede a si mesmo `INHERIT FALSE, SET TRUE`, dá `CREATE` no schema aos dois papéis, troca o dono e revoga tudo na mesma transação, com `GRANTED BY lupa_migrator`. Resta só o vínculo da F-03.
2. **Política do janitor.** `raw_deleted_at IS NULL` não pode entrar na política de `SELECT`: o PostgreSQL também a aplica à linha nova, e registrar a exclusão falha com `42501`. A condição fica na política de `UPDATE` e na consulta. Por isso o janitor ainda enxerga, nas colunas permitidas, fotos já apagadas; o ISO-DB-23 do A6 espera o contrário.
3. **Backup.** `pg_dump` pelo dono falha com `FORCE RLS`: `query would be affected by row-level security policy`. Ver D-09.
4. **Dado em migration.** O dono sem contexto vê zero linhas. Migration de dados precisa percorrer os municípios, definindo o contexto.
5. O índice global de `memberships` falha com `23505`, o que revela vínculo em outro município. A mensagem ao gestor deve ser genérica (ADR §7, riscos aceitos).

### 3.4 Autorização por papel e códigos 401, 403 e 404

Ordem de verificação: credencial (401) → tipo de credencial (`wrong_principal`) → vínculo (`no_membership`) → papel e ação (`role_forbidden`) → corpo (422) → objeto no escopo (404) → conflito (409). O 403 sai antes de procurar o objeto e por isso não revela existência.

| Situação | Resposta |
|---|---|
| Token vencido | 401 `token_expired` |
| Dispositivo revogado | 401 `device_revoked` |
| Credencial ausente, malformada ou desconhecida; código de cadastro inválido, usado ou vencido | 401 `credential_invalid` |
| Token de dispositivo em rota de usuário, ou o inverso | 403 `wrong_principal` |
| Usuário sem vínculo ativo, ou município inativo (**[P]**) | 403 `no_membership` |
| Papel que nunca executa a ação, inclusive `auditor` em qualquer escrita | 403 `role_forbidden` |
| Objeto inexistente, de outro município, de outra secretaria, não atribuído ou de outro dispositivo | 404 `not_found` |
| Foto do município, vinculada, sem anonimização aprovada | 409 `privacy_pending` ou `privacy_failed` |
| `tenant_id` no corpo ou na query | 422 `invalid_request` |
| `tenant_id` em cabeçalho | nunca lido |

| Papel | Escopo (R1 §5; detalhe **[P]**) | Ações humanas (**[P]**) |
|---|---|---|
| `municipal_admin` | todo o município | as 11; decide revisões; gere dispositivos; exporta |
| `reviewer` | a sua secretaria e as ocorrências ainda sem secretaria; sem secretaria no vínculo, todo o município | as 11; decide revisões |
| `field_operator` | só as atribuídas a ele | `iniciar_atendimento`, `reportar_reparo` |
| `auditor` | todo o município, leitura | nenhuma; lê revisões; exporta |

## 4. Ordem proposta das migrations

Cada migration cria tabela, constraints, índices, RLS e grants juntos, e tem downgrade. Nenhuma depende de dados.

| Nº | Conteúdo | Tarefa |
|---|---|---|
| 0001 | Extensão `postgis`; os sete papéis da §3; função auxiliar de tenant corrente. | T01 |
| 0002 | `municipalities`, `departments`, `memberships`, com o índice de vínculo ativo; `resolve_membership`. | T01 |
| 0003 | `camera_profiles`, `devices`, `device_enrollment_codes`, `shifts`; `resolve_device` e `consume_enrollment_code`. | T01 |
| 0004 | `audit_events`. | T01 |
| 0005 | `photos` com constraints, índices, colunas de privacidade e políticas do janitor. | T01 (schema), T03 (uso) |
| 0006 | `jobs` e as seis funções da fila. | T03 |
| 0007 | `model_versions`, `detections`. | T04, coordenado com A3 |
| 0008 | `occurrences`, `occurrence_observations`, `occurrence_events`, `occurrence_photo_links`, `review_items`, `review_candidates`, `review_item_detections` e o gatilho do ponto manual. | T05/T06, coordenado com A4 |

O T01 pede "dois tenants isolados em teste" e "constraints tenant": 0001 a 0005 bastam para isso. O T01 congela 0001 a 0005; de 0006 em diante seguem como proposta até T03 a T06 (ADR §5). O upload de foto só fica completo com 0006. Papéis são globais no cluster: o downgrade de 0001 não os remove se outro banco os usar.

## 5. Máquinas de estados

### 5.1 Foto (R1 §2, ADR §4 e §5)

| De | Para | `privacy_state` | Quem | Condição |
|---|---|---|---|---|
| (nova) | `received` | `pending` | API | objeto em quarentena e job `sanitize` persistidos na mesma confirmação |
| `received` | `sanitizing` | `pending` | sanitizador | lease do job obtido |
| `sanitizing` | `sanitized` | `approved` | sanitizador | objeto tratado gravado, `redacted_sha256` e versão da política registrados e job `detect` criado por `complete_sanitize_job`, na mesma transação |
| `sanitizing` | `privacy_failed` | `failed` | sanitizador | falha de anonimização, com `sanitize_error`; sem inferência e sem URL |
| `sanitizing` | `failed` com `sanitize_error` | `failed` | sanitizador | tentativas esgotadas (proposta do R1: 5) ou imagem que não decodifica |
| `sanitizing` | `received` | `pending` | sanitizador | **[P]** novo claim de lease vencido recomeça do estado anterior |
| `privacy_failed` | `sanitizing` | `pending` | sanitizador | **[P]** reprocessamento explícito, com novo `input_version`, só enquanto o original existir |
| `received`, `sanitizing`, `privacy_failed` | `failed` com `raw_expired` | `failed` | `lupa_janitor` | `raw_expires_at` vencido sem aprovação; o original é apagado mesmo assim |
| `sanitized` | `detecting` | `approved` | detector | lease do job obtido |
| `detecting` | `processed` | `approved` | detector | detecções gravadas (zero detecções é resultado válido) |
| `detecting` | `sanitized` | `approved` | detector | **[P]** novo claim de lease vencido |
| `detecting` | `failed` com `detect_error` | `approved` | detector | erro não recuperável ou tentativas esgotadas |

- **Prazo.** `raw_expires_at` é **[P]** 23 h após o recebimento, para que a varredura do janitor caiba nas 24 h mesmo com os workers parados (ADR E-04). A ordem é: marcar `failed`, apagar o objeto, gravar `raw_deleted_at` só depois da remoção confirmada. Original já anonimizado é apagado na varredura seguinte. A expiração do bucket é a segunda camada.
- Suspender a exclusão por ordem do controlador (ADR E-07) não tem função na v1.
- Ninguém vê o original para revisar falha. `failed` é terminal (ADR F-07).
- O sanitizador atrasado perde a corrida: a aprovação exige `processing_state = 'sanitizing'` e `raw_deleted_at IS NULL`, e a conclusão exige `lease_token` válido.
- Reprocessar a detecção cria nova execução (novo `jobs.input_version` e, portanto, novo `run_id`) sem sobrescrever a anterior nem mudar o estado `processed`.

### 5.2 Ocorrência (R1 §2 a §4, ADR §2)

| De | Ação (evento) | Para | Observação |
|---|---|---|---|
| (nova) | sistema `candidata_criada`, ou `criar_ocorrencia` em revisão | `candidate` | |
| `candidate` | `confirmar` | `confirmed` | informa a gravidade (0; 0,5; 1) |
| `candidate`, `confirmed`, `reopened` | `rejeitar` | `rejected` | ADR E-17. Detecção nova da mesma classe no raio vai a revisão, não cria ocorrência |
| `confirmed`, `reopened` | `atribuir` | `assigned` | ADR E-17 |
| `assigned` | `atribuir` | `assigned` | **[P]** troca de responsável |
| `assigned` | `iniciar_atendimento` | `in_progress` | |
| `assigned`, `in_progress` | `reportar_reparo` | `repair_reported` | só texto (ADR D-21); congela a idade; `assigned →` direto segue o teste do T06 |
| `repair_reported` | `pedir_retorno` | `in_progress` | resolve a pendência `verificacao`; a idade volta a contar da última reabertura ou, sem ela, de `first_seen_at` (ADR F-10) |
| `repair_reported` | `verificar` | `verified_closed` | exige foto em `occurrence_photo_links`, posterior ao reporte e com `approved`; resolve a pendência `verificacao` |
| `verified_closed` | `reabrir` | `reopened` | exige a detecção de uma pendência aberta; grava vínculo `reabertura`, resolve a pendência e reinicia a idade |
| qualquer, exceto `rejected` | `corrigir` | mesmo estado | ponto (passa a `manual`), tipo ou secretaria |
| qualquer não encerrado | `unir`, `separar` | mesmo estado | movem vínculos; a ocorrência nova de `separar` nasce em `candidate`. Estado da ocorrência esvaziada por `unir`: D-11 |
| qualquer | sistema `observacao_vinculada`, `passagem_sem_deteccao`, `revisao_resolvida` | mesmo estado | incrementa a versão |

Toda transição é um evento append-only com `version = version anterior + 1`, gravado na mesma transação que atualiza `occurrences.version`, sob `SELECT ... FOR UPDATE` da ocorrência. `expected_version` diferente da atual: 409. Transição fora da tabela: 422 `invalid_transition` **[P]**. O sistema nunca muda o estado de ocorrência existente.

### 5.3 Pendência de revisão (ADR D-08)

| De | Decisão | Para | Efeito |
|---|---|---|---|
| (nova) | sistema | `open` | ao menos uma candidata; sem ocorrência nem ordem de serviço |
| `open` | sistema, nova passagem com a mesma ocorrência e tipo | `open` | atualiza `last_seen_at` e `detection_count`; detecção nova vai a `review_item_detections` |
| `open` | `vincular` | `resolved` | vínculo `observacao`, ou `historica` se a foto é anterior ao reparo; evento na ocorrência |
| `open` | `criar_ocorrencia` | `resolved` | nova ocorrência em `candidate` com as detecções vinculadas |
| `open` | `descartar` | `resolved` | as detecções ficam sem vínculo |
| `open` | ação `reabrir`, `verificar` ou `pedir_retorno` na ocorrência | `resolved` | ver §5.2 |

Tipos: `associacao`; `reabertura`, para detecção posterior a `verified_closed`; `verificacao`, para foto posterior ao reporte de reparo, sem detecção ou com ela (reparo contestado, ADR F-11). Em `verificacao`, `resolve` só aceita `descartar`. Foto anterior ao fechamento que chega depois entra como `historica`, sem pendência (ADR E-17). Baixa qualidade sem candidata cria ocorrência em `candidate`, com flag (ADR F-09).

A decisão vale para todas as detecções da pendência. **[P]** `expected_detection_count` impede decidir sobre detecção que a pessoa não viu: se mudou, 409 `version_conflict`.

Decisão repetida com o mesmo `client_request_id` devolve o resultado; com outro, 409 `review_already_resolved`.

### 5.4 Cadastro de dispositivo

Código: emitido → usado (uma vez) ou vencido, sem volta. Dispositivo: ativo → revogado, sem volta; o aparelho revogado precisa de novo código e nasce como novo dispositivo.

## 6. Catálogo de testes para o T01

Todos com Postgres/PostGIS real local, dois tenants (A e B) e fixtures sintéticas. JPEG gerado pelo teste, digest real.

### 6.1 Contrato

| ID | O que prova |
|---|---|
| CT-01 | O documento OpenAPI é válido e sua versão e digest estão arquivados. |
| CT-02 | As rotas servidas são exatamente os 22 pares método+rota: 15 do R1 §3 e 7 do ADR D-18. |
| CT-03 | O exemplo de metadata do R1 é aceito; cada campo obrigatório removido gera 422. |
| CT-04 | Limites de `lat`/`lon`, `accuracy_m` e `speed_mps` negativos, `heading_deg` 360, `heading_source` fora da lista, `seq` negativo, `sha256` malformado e datas sem fuso geram 422. |
| CT-05 | `tenant_id` em qualquer corpo ou query é recusado, e o tenant gravado é o da credencial. |
| CT-06 | Todo erro tem `code`, `message`, `request_id` e não vaza caminho, SQL nem dado pessoal. |
| CT-07 | Foto nova: 202 com `processing_state=received`, `duplicate=false`. |
| CT-08 | Reenvio com mesmo ID e digest: 200 com estado real; existe uma foto e um job. |
| CT-09 | Mesmo ID com digest diferente: 409; o registro original não muda. |
| CT-10 | JPEG acima de 5 MiB: 413. Bytes que não são JPEG, digest que não confere ou imagem acima de 12 MP: 422. |
| CT-11 | Turno: 201 na criação, 200 na repetição; fechamento antes das fotos ainda aceita upload do turno. |
| CT-12 | `limit=201` gera 422; `limit=200` é aceito; percorrer por cursor devolve cada item uma vez, com inserções concorrentes. |
| CT-13 | Evento com `expected_version` antiga: 409. Mesmo `client_request_id` e mesmo corpo: devolve o evento existente e a versão não muda. |
| CT-14 | `action` fora das onze (R1 §3 e ADR D-06) ou payload com campo não autorizado: 422. Não existe `PATCH` de status. |
| CT-15 | `/healthz` e `/readyz` respondem sem autenticação e sem dados; `/readyz` devolve 503 com banco fora. |
| CT-16 | Token de dispositivo não acessa rota de usuário, e JWT de usuário não envia foto: 403 `wrong_principal`. |
| CT-17 | Constraints do banco recusam escrita direta de `NaN`, `Infinity`, bbox fora de [0,1], `x_min >= x_max`, confiança 1,5 e estado desconhecido. |
| CT-18 | Cada linha da tabela de códigos da §3.4 devolve o status e o `code` previstos. |
| CT-19 | Código de cadastro: uso único sob concorrência; falha no cadastro devolve o código; vencido e usado são indistinguíveis. |
| CT-20 | Original apagado em até 24 h com o sanitizador parado, falhando ou atrasado e só o janitor ativo; a foto termina em `failed` com `raw_expired`. |
| CT-21 | CSV: `lat` e `lon` negativas saem sem apóstrofo; texto iniciado por `=`, `+`, `-`, `@`, tabulação ou retorno de carro recebe apóstrofo. |
| CT-22 | `GET /v1/coverage` não devolve velocidade, horário por ponto nem identificação de motorista. |

### 6.2 Isolamento com dois tenants

O catálogo único é o do A6, em [a6-plano-de-ci-e-isolamento.md](a6-plano-de-ci-e-isolamento.md) (ADR D-15). Os casos `ISO-01` a `ISO-13` deste documento foram removidos para a fusão; o texto original está no commit e9dce5d.

A correspondência caso a caso está no §1.9 daquele arquivo. Os defeitos provados na §3.3 são cobertos por ISO-DB-05, 13 a 17, 19, 21 a 24, ISO-STO-07 a 12 e ISO-JOB-02, 06 a 09 e 11.

## 7. Propostas de alteração de contrato e resolução

Histórico mantido. A coluna "Resolução" registra o que o ADR-0002 decidiu e o que esta versão aplicou.

| ID | Lacuna | Proposta | Impacto | Resolução |
|---|---|---|---|---|
| PAC-01 | Cobertura por segmento. `GET /v1/coverage` existe, mas nenhuma tabela guarda trajeto ou lacuna; `shifts.route_id` não aponta para nada. | Tabela `shift_coverage_segments (tenant_id, id, shift_id, seq, path geography(LineString,4326), started_at, ended_at, kind)` com `kind IN ('covered','gap')` e `gap_reason` quando lacuna. Derivada no servidor a partir de fotos consecutivas; lacuna quando a distância entre capturas excede um limiar configurado. `CoverageReport` passa a devolver os segmentos. | A2 (migration, endpoint), A4 (regra), A5 (mapa). | **Fora da v1** (ADR D-11). A cobertura deriva dos pontos das fotos. |
| PAC-02 | Motivo das lacunas. O app conta descartes por motivo (R1 §4, R1.1 §4), mas o contrato não os transporta, então o servidor não distingue "não passou" de "passou e descartou". | Campo opcional `discard_counts` em `ShiftCloseRequest`, objeto com chaves de domínio fechado (tempo, precisão, qualidade, espaço, velocidade) e inteiros >= 0; coluna `jsonb` em `shifts`. | A1 (envio), A2. | **Aplicada** (ADR D-11): `discard_counts` com oito motivos (ADR E-09), no fechamento do turno e em `shifts`. |
| PAC-03 | Estado de privacidade explícito. O endpoint de evidência exige "aprovação explícita da anonimização registrada no artefato tratado" (R1 §3) e o R1.1 §2 fala em versão da política e configuração do modelo, mas `photos` não tem campo para isso. Hoje a aprovação seria inferida de `processing_state`. | Colunas em `photos`: `privacy_state IN ('pending','approved','failed')`, `privacy_policy_version`, `privacy_model_version_id`, `privacy_approved_at`; CHECK: `redacted_key` só é não nulo com `privacy_state='approved'`. Expor `privacy_state` em `PhotoStatus` e em `Observation`. | A2, A3 (versão do redator), A6 (auditoria). | **Aplicada em parte** (ADR §4): `privacy_state` e versão da política em `photos`, `PhotoStatus` e observação. Sem `privacy_model_version_id` nem `privacy_approved_at`: a versão da política identifica também o modelo. |
| PAC-04 | Incerteza no contrato. `uncertainty_m` já existe e está exposto; falta dizer como o ponto foi obtido. O contrato interno `PositionEstimate` tem `method`, mas `detections` não guarda. | Coluna `position_method` em `detections` e em `occurrences` (por exemplo: projeção calibrada, ponto de captura, correção humana), exposta na API, para o painel mostrar "estimado" (R1 T05). | A2, A4, A5. | **Aplicada** (ADR D-03). |
| PAC-05 | Código de cadastro. `POST /v1/device/enroll` consome código emitido por gestor, mas não há tabela nem rota para emitir, nem rota para revogar dispositivo. | Tabela `device_enrollment_codes (tenant_id, id, code_hash, expires_at, used_at, created_by)` e duas rotas de gestor. | A2, A5, A6. | **Aplicada** (ADR D-16 e D-18): tabela e três rotas de gestão, com a listagem. |
| PAC-06 | Ações ausentes. `rejected` e `in_progress` são estados sem ação que leve a eles. | Acrescentar `rejeitar` e `iniciar_atendimento` às ações do evento humano. | A2, A5. | **Aplicada** (ADR D-06), com `pedir_retorno`. |
| PAC-07 | Evidência de reparo pela equipe. O R1 §2 diz que o usuário "insere evidência", mas só o dispositivo envia foto. | Decidir se a evidência humana entra por rota própria (passando pela mesma quarentena e anonimização) ou se só repassagens de veículo servem de evidência no MVP. | A2, A3, A5, A6. | **Decidida** (ADR D-21, [Theo]): só nova passagem de dispositivo; `reportar_reparo` aceita texto. |

### 7.1 Resposta aos pedidos de A1, A4 e A5 (A2-4)

| Pedido | Resposta |
|---|---|
| A1: `public_id`, formato e validade do código | No YAML. Código de 8 a 128 caracteres; validade de 15 min **[P]**. |
| A1: expirado ou revogado; validade do token | 401 com código (ADR D-13). `expires_in` informa a validade; o valor segue em aberto (D-03). |
| A1: `camera_profile` atribuído | **[P]** definido na emissão do código e devolvido no cadastro. |
| A1: configuração remota do gate | Fora da v1. Os valores vão no app. |
| A1: `app_version`, contadores, `fix_age_ms`, precisão e origem do heading | No YAML (ADR D-11 e D-12). |
| A1: total de fotos no fechamento | Fora da v1. `seq` já revela lacuna de envio. |
| A1: fonte do fix | Fora da v1: o ADR D-12 só prevê a origem do heading. |
| A1: multipart, digest, respostas terminais, `Retry-After`, relógio | No YAML: partes `metadata` e `image`, digest em `metadata.image.sha256`; 409, 413 e 422 terminais; 422 `capture_out_of_range`. Janela em aberto (D-06). |
| A4: parâmetros de `camera_profiles` | `intrinsics` e `calibration` em `jsonb` **[P]**; não aparecem na API. |
| A4: incerteza anulável, `position_method`, `quality_flags` | Aplicado; lista de flags **[P]**. |
| A4: instantes de reparo | Derivados dos eventos (ADR D-09). |
| A4: `link_type`, unicidade, pendência, fatores | Aplicado (ADR §2, E-12 a E-15 e F-05). |
| A4: `AssociationDecision` | Contrato interno, fora da OpenAPI. Regra, raio, motivo e candidatas ficam em `review_items` e `review_candidates`. |
| A4: execução ativa com zero detecções | **[P]** `run_id = jobs.id` (§2.3). Ativa é a execução `done` mais recente da foto. |
| A4: `via_ref` | Fora da v1. |
| A5: L1 sessão, L2 secretarias | `GET /v1/me` e `GET /v1/departments`. Lista de responsáveis: não há rota (D-12). |
| A5: L3, L4, L7, L8 | No YAML: corpos, 11 ações com payload, `reason` sempre obrigatório, `position_method`, `bbox` e `confidence`. |
| A5: L5 ações permitidas na ficha | Fora da v1. A regra está na §3.4 e na §5.2. |
| A5: L6 filtros extras e total; L9 endereço | Fora da v1. |
| A5: L10 foto de reparo pela equipe | Fora da v1 (ADR D-21). |
| A5: L11 candidato a verificação | Pendência `verificacao` em `GET /v1/reviews` (ADR E-12), e evento `passagem_sem_deteccao` no histórico. |
| A5: L12, L13 | Parâmetros e colunas no YAML. Proximidade: I-15. Limite de linhas do CSV em aberto. |
| A5: L14 mapa base | Não é contrato de API. |

### 7.2 Defeitos da revisão cruzada

| ID | Resolução |
|---|---|
| A2-1 | As funções da fila pertencem a `lupa_queue`, com política própria. Defeito reproduzido e correção provada (§3.3). |
| A2-2 | Funções de `lupa_resolver` e um vínculo ativo por usuário (§3.1). |
| A2-3 | Matriz por tabela, coluna e papel (§3.2). |
| A2-4 | §7.1. |
| A2-5 | Apóstrofo só em coluna de texto (ADR D-17). |
| A2-6 | `client_request_id` para idempotência; `request_id` só para correlação. |
| A2-7 | Limite sem fonte citada é proposta, declarado no topo do YAML e deste documento. |
| A2-8 | Tabela única na §3.4 (ADR D-13 e D-14). |

## 8. Inconsistências encontradas no R1 e no R1.1

| ID | Onde | Problema | Sugestão | Resolução |
|---|---|---|---|---|
| I-01 | R1 §3, primeiro parágrafo e tabela | "Todas as tabelas de domínio têm tenant_id, UUID, created_at", mas `municipalities` e `model_versions` não têm `tenant_id`, e `memberships` e `occurrence_observations` não têm `id`. | Declarar as exceções: as duas primeiras são globais; as duas últimas têm chave natural. | Exceções mantidas: `municipalities` e `model_versions` globais; vínculos com chave natural. |
| I-02 | R1 §2 contra §3 | Texto dos estados cita `expires_at`; a tabela tem `raw_expires_at`. A tabela chama o estado de `processing_state`. | Usar `raw_expires_at` e `processing_state`. | Aplicada. |
| I-03 | R1 §2 contra §3 | Estados `rejected` e `in_progress` existem, mas as oito ações não incluem rejeitar nem iniciar atendimento. O §4 ainda cita "solicita retorno". O teste do T06 pula `in_progress`. | PAC-06, ou remover `in_progress` do MVP. | **Resolvida** (ADR D-06). |
| I-04 | R1 §2, §3, §4 e T06 | Três grafias para o mesmo conceito: estado `repair_reported`, ação `reportar_reparo`, campo `reported_repair_at` (que não existe em `occurrences`), e `Repair_reported` no T06. | Estado `repair_reported`; o instante vem do evento, sem coluna nova. | **Resolvida** (ADR D-09). |
| I-05 | R1 §3, exemplo contra tabela | A metadata envia `camera_profile: "front-fixed-v1"` (texto); as tabelas usam `camera_profile_id` (UUID) e `camera_profiles` tem `id` e `version`, sem código textual. | Coluna `code` em `camera_profiles` e resolução `(tenant, code, version)` na API. | Aplicada como **[P]**; o ADR não trata. |
| I-06 | R1 §3 contra §5 | Endpoints falam em "gestor"; os papéis são `municipal_admin`, `reviewer`, `field_operator`, `auditor`. | Trocar "gestor" por `municipal_admin`. | **Resolvida**: `municipal_admin` (ADR D-18 para dispositivos). |
| I-07 | R1 §3 | `shifts.route_id` e "métricas por rota" não têm tabela de rotas. | Definir rotas (PAC-01) ou tirar `route_id` do v1. | **Aberta**: `route_id` segue sem tabela. |
| I-08 | R1 §3 | `occurrences.assigned_to` não diz a que se refere (usuário, membership ou secretaria). | `user_id` com membership `field_operator` ativa no tenant. | Aplicada como **[P]**; o ADR não trata. |
| I-09 | R1 §3, tabela contra contrato interno | `detections` tem "chave única por execução e ordinal" sem coluna `ordinal`; o contrato interno usa `model_id` e a tabela `model_version_id`; `sanitize` recebe `profile_id: str`. | Coluna `ordinal`; nome único `model_version_id`. | Aplicada como **[P]**. |
| I-10 | R1 §3 | `occurrence_events` usa `actor_device/worker` (uma ou duas colunas?) e `timestamp`; `audit_events` usa `occurred_at`. | Duas colunas de ator; `occurred_at` nas duas tabelas. | Duas colunas de ator; o nome `timestamp` do R1 foi mantido. |
| I-11 | R1 §3 | `jobs.state`, `shifts.state`, `occurrence_observations.link_type`, `event_type` e `departments.type` não têm valores enumerados. | Enumerar no T01. | **Resolvida** para `link_type` (ADR §2); os demais são **[P]**, e `departments.type` segue livre. |
| I-12 | R1 §3 | `POST /v1/shifts` devolve 201/200 e não define conflito; fotos não definem o caso de mesmo `(shift, seq)` com `photo_id` diferente. | 409 nos dois casos. | Aplicada como **[P]**: 409. |
| I-13 | R1 §3 | Evento humano: `request_id` repetido com corpo diferente não tem resposta definida; transição inválida também não. | 409 e 422. | Aplicada como **[P]**: 409 e 422. |
| I-14 | R1 §3 | `type` em `occurrences` e `class_code` em `detections` nomeiam o mesmo domínio; os valores não estão fixados (R1 usa "buraco/entulho", R1.1 usa "pothole"). | Um nome e uma lista, definidos com o A3. | **Resolvida** (ADR D-01). |
| I-15 | R1 §3 | `/v1/day-list` ordena por "proximidade configurada" sem dizer proximidade de quê. | Ponto de referência por secretaria em `settings`. | **Aberta**. |
| I-16 | R1 §8 contra handoff e R1.1 §6 | R1: o integrador controla contrato e migrations. Handoff manda o A2 "congelar" o schema, e o R1.1 §6 atribui o congelamento a "T01 — API/dados". | A2 propõe; integrador congela. | **Resolvida**: congela no T01, pelo integrador (ADR, Status). |
| I-17 | R1 §7 T01 | O arquivo final é `docs/protocols/openapi.yaml`; este rascunho está em `docs/protocols/t00/`. | Mover e renomear no congelamento. | Mantida para o T01. |

## 9. Decisões em aberto para o integrador

| ID | Decisão | Resolução |
|---|---|---|
| D-01 | O T01 congela as oito migrations ou só 0001 a 0005, deixando detecções e ocorrências para revisão com A3 e A4? | **Resolvida**: só 0001 a 0005 (ADR §5). |
| D-02 | Banco hospedado no Supabase ou PostgreSQL próprio com Supabase só para identidade? Isso define se a RLS usa a variável de sessão desta proposta ou as funções de JWT do Supabase, e se os papéis da §3 são viáveis. | **Resolvida para o T01** (ADR §5, [Theo]): PostgreSQL com PostGIS local, sem função exclusiva do Supabase. Hospedagem aberta. |
| D-03 | Forma da credencial do dispositivo (campos de `enroll` e `token`) e duração do token. | **Aberta**: campos propostos no YAML; falta a duração do token. |
| D-04 | Códigos de classe: português ou inglês; e se ações do evento ficam em português como no R1. | **Resolvida** (ADR D-01 e D-02). |
| D-05 | Formato de `bbox` na query, padrão de `limit`, e conteúdo mínimo de `GET /v1/coverage` enquanto PAC-01 não é decidida. | Cobertura **resolvida** (ADR D-11). `bbox` e padrão de `limit` seguem **[P]**. |
| D-06 | Limite de 12 MP e janelas de relógio e de área geográfica ficam só na API ou também como CHECK no banco? | **Aberta**. |
| D-07 | "Uma detecção não cria duas ordens de serviço ativas" (R1 §4): a PK de `occurrence_observations` permite a mesma detecção em duas ocorrências. Impor `UNIQUE (tenant_id, detection_id)` impede isso, mas obriga `unir`/`separar` a mover vínculos em vez de copiar. Qual das duas? | **Resolvida**: `UNIQUE (tenant_id, detection_id)`; `unir` e `separar` movem (ADR §2). |
| D-08 | Quais das PAC-01 a PAC-07 entram na v1 congelada. | **Resolvida**: ver §7. |

Pontos abertos por esta revisão. Passam como **pendência do T01** (ADR §8), salvo D-13, resolvida:

| ID | Decisão | Sugestão do A2 |
|---|---|---|
| D-09 | Papel de backup. `pg_dump` não funciona com `FORCE RLS` sem `BYPASSRLS`, e o ADR não prevê exceção. | Papel só de leitura com `BYPASSRLS`, usado apenas pelo backup, registrado em ADR. |
| D-10 | Expurgo por retenção (30 dias e 12 meses, R1 §5). Ninguém tem `DELETE`, e `photos` não tem campo que registre a remoção da imagem tratada. | Definir papel e campo no T08. |
| D-11 | Estado da ocorrência esvaziada por `unir`. Se continua ativa, atrai novas detecções; se vai a `rejected`, manda toda detecção próxima a revisão. | Coluna `merged_into_id`, que a tira de listas e da associação. |
| D-12 | `atribuir` exige um usuário, mas nenhuma das 22 rotas lista responsáveis, e `memberships` não tem nome. | Devolver em `GET /v1/departments` os usuários ativos, com nome de exibição. É dado pessoal: precisa de decisão. |
| D-13 | Candidato a verificação de reparo fora de `GET /v1/reviews`. | **Resolvida** (ADR E-12). |
| D-14 | Código para usuário sem AAL2. O ADR fecha os códigos de 401 e 403 e não o cita. | 403 `mfa_required`. Até lá, 401 `credential_invalid`. |
| D-15 | Gravidade errada não pode ser corrigida: só `confirmar` a informa. | Aceitar `severity` em `corrigir`. |
| D-16 | A F-02 não cita o `INSERT` em `jobs` que a criação do job `detect` exige. | Aplicado aqui, com política restrita ao tipo; registrar no ADR. |
| D-17 | `verificacao` aberta sem detecção e depois contestada: o detector não pode mudar `reason` (F-04). | A interface trata `detection_count > 0` como reparo contestado. |
| D-18 | Quem reenfileira foto em `privacy_failed` e nova execução de `detect`. O R1 §3 pede reprocessamento explícito, e nenhuma rota ou função o faz. | Função operacional no T03. |
| D-19 | ISO-DB-23 espera que o janitor não veja foto já apagada; o PostgreSQL não permite isso na política de `SELECT` (§3.3). | Ajustar o caso no T01. |
| D-20 | Reconciliação de órfãos é do janitor (F-02), mas exige listar o storage e ler `redacted_key`, privilégios que ele não tem. | Definir no T03. |
