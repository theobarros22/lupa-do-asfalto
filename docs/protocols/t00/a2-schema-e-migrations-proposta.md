# Lupa do Asfalto — proposta de schema, migrations e testes de contrato

- **Tarefa:** T00, preparação de T01/T03/T06
- **Agente:** A2 — API/Dados
- **Status:** PROPOSTA, não congelada. Gate 0 pendente.
- **Data:** 2026-12-22
- **Commit base:** bad80f6

Este documento é especificação. Não contém migration executável nem código de produto. Acompanha `a2-openapi-v1-proposta.yaml`. O que vem do R1 está citado pela seção; o que é sugestão do A2 está marcado **[P]**. O congelamento é do integrador, no T01.

## 1. Convenções (R1 §3)

- Toda tabela de domínio: `tenant_id uuid NOT NULL`, `id uuid`, `created_at timestamptz NOT NULL DEFAULT now()`. **[P]** PK composta `(tenant_id, id)`; o R1 pede `UNIQUE (tenant_id, id)` e FKs compostas, e a PK composta entrega os dois.
- Toda FK entre tabelas de domínio é composta: `(tenant_id, x_id) REFERENCES x (tenant_id, id)`. Pai e filho de municípios diferentes não se ligam.
- Datas em `timestamptz`; pontos em `geography(Point,4326)` (longitude, latitude); distâncias em metros.
- **[P]** Domínios fechados como `text` + `CHECK (col IN (...))`, e não `ENUM` nativo, para que downgrade de migration seja simples (R1 §5 pede migrations reversíveis quando possível).
- **[P]** Valores finitos: os tipos de ponto flutuante aceitam `NaN` e `Infinity`, e o PostgreSQL ordena `NaN` acima de todos os valores, de modo que `NaN >= 0` é verdadeiro e uma faixa só com limite inferior não o barra. Toda coluna numérica de medida leva `CHECK (col > '-Infinity' AND col < 'Infinity')` além da faixa; o limite superior exclui também `NaN`. Abaixo isso aparece como "finito".

## 2. Tabelas

Somente as tabelas do R1 §3. Colunas que o R1 não lista estão marcadas **[P]**.

### 2.1 Cadastro

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `municipalities` | `id uuid`, `name text`, `timezone text`, `settings jsonb`, `active boolean`, `created_at` | PK `(id)`. É o próprio tenant: não tem `tenant_id`. `timezone` não vazio. |
| `departments` | `tenant_id`, `id`, `name text`, `type text`, `created_at` | PK `(tenant_id,id)`; FK `tenant_id → municipalities(id)`; **[P]** `UNIQUE (tenant_id,name)`. |
| `memberships` | `tenant_id`, `user_id uuid`, `department_id uuid NULL`, `role text`, `active boolean`, `created_at` | FK `(tenant_id,department_id) → departments`; `role IN ('municipal_admin','reviewer','field_operator','auditor')` (R1 §5); "unique por atribuição": **[P]** índice único em `(tenant_id, user_id, role, coalesce(department_id, zero-uuid))`. `user_id` é o `sub` do provedor de identidade, sem FK. |
| `camera_profiles` | `tenant_id`, `id`, `version text`, `orientation text`, `intrinsics jsonb` (FOV), `mounting_height_m real`, `pitch_deg real`, `resolution_w int`, `resolution_h int`, `calibration_report_hash text`, `created_at`; **[P]** `code text` | PK `(tenant_id,id)`; altura finita e > 0; resolução > 0; **[P]** `UNIQUE (tenant_id,code,version)` (ver I-05). |
| `devices` | `tenant_id`, `id`, `public_id text`, `key_hash text`, `camera_profile_id uuid NULL`, `last_seen_at`, `revoked_at`, `created_at` | PK `(tenant_id,id)`; `UNIQUE (public_id)` global (o login do aparelho precede o tenant); FK `(tenant_id,camera_profile_id) → camera_profiles`. |
| `shifts` | `tenant_id`, `id` (UUID local do app), `device_id`, `started_at`, `ended_at NULL`, `state text`, `route_id uuid NULL`, `created_at` | PK `(tenant_id,id)`; `UNIQUE (tenant_id,id,device_id)` para servir de alvo à FK de `photos`; FK `(tenant_id,device_id) → devices`; **[P]** `state IN ('open','closed')`; `ended_at IS NULL OR ended_at >= started_at`. `route_id` sem FK (ver I-07). |

### 2.2 Fotos e fila

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `photos` | `tenant_id`, `id` (UUID do app), `shift_id`, `device_id`, `seq int`, `captured_at`, `gps_at`, `capture_point geography(Point,4326)`, `accuracy_m real`, `heading_deg real NULL`, `speed_mps real NULL`, `camera_profile_id`, `width int`, `height int`, `sha256 bytea`, `raw_key text NULL`, `redacted_key text NULL`, `redacted_sha256 bytea NULL`, `processing_state text`, `raw_expires_at`, `raw_deleted_at NULL`, `created_at`; **[P]** `error_code text NULL` | PK `(tenant_id,id)`; `UNIQUE (tenant_id,shift_id,seq)`; FK `(tenant_id,shift_id,device_id) → shifts (tenant_id,id,device_id)` (o dispositivo pertence ao turno e ao tenant); FK `(tenant_id,camera_profile_id) → camera_profiles`. Ver constraints abaixo. |
| `jobs` | `tenant_id`, `id`, `job_type text`, `target_id uuid`, `input_version text`, `state text`, `attempts int`, `next_run_at`, `lease_until NULL`, `lease_token uuid NULL`, `error_code text NULL`, `created_at` | PK `(tenant_id,id)`; `UNIQUE (tenant_id,job_type,target_id,input_version)`; **[P]** `job_type IN ('sanitize','detect','delete_raw','reconcile')`; **[P]** `state IN ('pending','running','done','failed')`; `attempts >= 0`; `(state='running') = (lease_token IS NOT NULL AND lease_until IS NOT NULL)`. `target_id` é polimórfico, sem FK. |

Constraints de `photos`:

- `seq >= 0`; `width > 0`, `height > 0`; **[P]** `width::bigint * height <= 12000000` (12 MP do R1 §3; decidir se fica no banco ou só na API).
- Latitude em [-90, 90] e longitude em [-180, 180]: `ST_Y(capture_point::geometry) BETWEEN -90 AND 90`, idem `ST_X` em ±180. A API valida antes; o CHECK protege contra escrita direta.
- `accuracy_m` finito e >= 0; `speed_mps` nulo ou finito e >= 0; `heading_deg` nulo ou finito e `>= 0 AND < 360`.
- `octet_length(sha256) = 32`; `redacted_sha256` nulo ou com 32 bytes.
- `processing_state IN ('received','sanitizing','sanitized','detecting','processed','privacy_failed','failed')`.
- Coerência com o estado: em `sanitized`, `detecting` e `processed`, `redacted_key` e `redacted_sha256` são NOT NULL; em `privacy_failed`, `redacted_key IS NULL`; `error_code` NOT NULL se e somente se o estado é `privacy_failed` ou `failed`.
- `raw_deleted_at IS NULL OR raw_key IS NOT NULL`; `raw_expires_at > created_at`.

### 2.3 Modelos e detecções

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `model_versions` | `id uuid`, `task text`, `artifact_digest text`, `data_manifest_digest text`, `config_hash text`, `license_ref text`, `metrics jsonb`, `approved_at NULL`, `active boolean`, `created_at` | PK `(id)`. Global, sem `tenant_id` (ver I-01). `UNIQUE (task, artifact_digest, config_hash)`; `NOT active OR approved_at IS NOT NULL`; **[P]** no máximo um ativo por tarefa: índice único parcial em `(task) WHERE active`. |
| `detections` | `tenant_id`, `id`, `photo_id`, `model_version_id`, `run_id uuid`, `ordinal int` (**[P]**, ver I-09), `class_code text`, `bbox_x_min`, `bbox_y_min`, `bbox_x_max`, `bbox_y_max` (`real`), `confidence real`, `candidate_point geography(Point,4326) NULL`, `uncertainty_m real NULL`, `quality_flags text[]`, `created_at` | PK `(tenant_id,id)`; FK `(tenant_id,photo_id) → photos`; FK `model_version_id → model_versions(id)`; `UNIQUE (tenant_id,run_id,ordinal)`. Imutável: sem `UPDATE`/`DELETE` para os papéis de aplicação. |

Constraints de `detections`: cada coordenada de caixa finita e em [0,1]; `bbox_x_min < bbox_x_max`; `bbox_y_min < bbox_y_max`; `confidence` finita e em [0,1]; `uncertainty_m` nula ou finita e >= 0; `ordinal >= 0`; `class_code` no domínio da taxonomia (hoje as duas classes do MVP; a lista é do A3). **[P]** quatro colunas em vez de uma coluna `bbox` para que os CHECKs sejam simples.

### 2.4 Ocorrências

| Tabela | Colunas e tipos propostos | Chaves, FKs e constraints |
|---|---|---|
| `occurrences` | `tenant_id`, `id`, `department_id NULL`, `type text`, `status text`, `estimate_point geography(Point,4326)`, `uncertainty_m real NULL`, `priority smallint`, `priority_factors jsonb`, `priority_version text`, `version int`, `first_seen_at`, `last_seen_at`, `assigned_to uuid NULL`, `created_at` | PK `(tenant_id,id)`; FK `(tenant_id,department_id) → departments`; `status IN ('candidate','confirmed','assigned','in_progress','repair_reported','verified_closed','rejected','reopened')`; `priority BETWEEN 0 AND 100`; `version >= 1`; `last_seen_at >= first_seen_at`; `uncertainty_m` nula ou finita e >= 0; faixas de lat/lon como em `photos`. `assigned_to` sem FK (ver I-08). |
| `occurrence_observations` | `tenant_id`, `occurrence_id`, `detection_id`, `link_type text`, `linked_at`, `actor text`, `created_at` | PK `(tenant_id,occurrence_id,detection_id)` ("unique por ocorrência/detecção"); FKs compostas para `occurrences` e `detections`. Ver D-07 sobre "uma detecção não cria duas ordens ativas". |
| `occurrence_events` | `tenant_id`, `id`, `occurrence_id`, `event_type text`, `actor_user_id uuid NULL`, `actor_device_id uuid NULL`, `actor_worker text NULL`, `before_json jsonb`, `after_json jsonb`, `reason text`, `request_id uuid NULL`, `version int`, `timestamp timestamptz` | PK `(tenant_id,id)`; FK `(tenant_id,occurrence_id) → occurrences`; `UNIQUE (tenant_id,occurrence_id,version)` (versão única por ocorrência); **[P]** `UNIQUE (tenant_id,occurrence_id,request_id)` parcial onde `request_id IS NOT NULL` (idempotência do evento humano); exatamente um ator preenchido (`num_nonnulls(...) = 1`). Append-only. |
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
| `occurrences (tenant_id, last_seen_at, id)` | **[P]** ordenação estável do cursor de `GET /v1/occurrences` |

## 3. Isolamento por tenant

1. **RLS em toda tabela de domínio**, com `ENABLE` e `FORCE ROW LEVEL SECURITY`, criada na mesma migration da tabela (R1 R8: "desde a primeira migração"). Política única por tabela: `USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')::uuid)` e o mesmo predicado em `WITH CHECK`. Sem a variável definida, ou com ela vazia depois de um `SET LOCAL` anterior na mesma conexão, a comparação resulta em NULL e nenhuma linha é visível: o padrão é fechado.
2. **Contexto por transação.** A API resolve o tenant pela identidade autenticada (token de dispositivo ou membership ativa) e executa `SET LOCAL app.tenant_id` dentro da transação. O cliente nunca informa tenant.
3. **Papéis de banco distintos**, todos `NOLOGIN` herdados por um usuário de conexão próprio, nenhum `SUPERUSER`, nenhum com `BYPASSRLS`, nenhum dono de tabela:

| Papel | Pode | Não pode |
|---|---|---|
| `lupa_migrator` | DDL; dono dos objetos. Usado só em migration. | Atender requisições. |
| `lupa_api` | Ler e escrever cadastro, turnos e ocorrências; `INSERT` em `photos` e `jobs`; `INSERT` em `occurrence_events` e `audit_events`. | `UPDATE`/`DELETE` em `detections`, `occurrence_events`, `audit_events`; ler `photos.raw_key`; alterar `redacted_*`. |
| `lupa_worker_sanitizer` | Ler `photos` incluindo `raw_key`; atualizar `redacted_key`, `redacted_sha256`, `processing_state`, `raw_deleted_at`, `error_code`; operar `jobs` dos tipos `sanitize`, `delete_raw`, `reconcile`. | Tocar em `detections` e `occurrences`. |
| `lupa_worker_detector` | Ler `photos` sem `raw_key` (privilégio por coluna); `INSERT` em `detections`, `occurrences`, `occurrence_observations`, `occurrence_events`; operar `jobs` do tipo `detect`. | Ler `raw_key`; alterar `redacted_*`. |

4. **Fila entre tenants.** O worker precisa reivindicar tarefas de qualquer município. **[P]** `claim_job` é função `SECURITY DEFINER` do `lupa_migrator`, que faz o `SELECT ... FOR UPDATE SKIP LOCKED`, filtra `job_type` pelo papel chamador e devolve `tenant_id`, `job_id` e `lease_token`. O worker então faz `SET LOCAL app.tenant_id` com o tenant devolvido e trabalha sob RLS normal. Alternativa descartada: política permissiva em `jobs` para os workers, que abriria a tabela inteira.
5. **Storage** espelha a separação (R1 §5): chaves aleatórias com prefixo por tenant; só a credencial do sanitizador lê o bucket de quarentena; a API só assina URL do bucket tratado.
6. **`model_versions`** é global e somente leitura para os papéis de aplicação.

## 4. Ordem proposta das migrations

Cada migration cria tabela, constraints, índices, RLS e grants juntos, e tem downgrade. Nenhuma depende de dados.

| Nº | Conteúdo | Tarefa |
|---|---|---|
| 0001 | Extensão `postgis`; papéis da §3; função auxiliar de tenant corrente. | T01 |
| 0002 | `municipalities`, `departments`, `memberships`. | T01 |
| 0003 | `camera_profiles`, `devices`, `shifts`. | T01 |
| 0004 | `audit_events`. | T01 |
| 0005 | `photos` com constraints e índices. | T01 (schema), T03 (uso) |
| 0006 | `jobs` e a função `claim_job`. | T03 |
| 0007 | `model_versions`, `detections`. | T04, coordenado com A3 |
| 0008 | `occurrences`, `occurrence_observations`, `occurrence_events`. | T05/T06, coordenado com A4 |

O T01 pede "dois tenants isolados em teste" e "constraints tenant": 0001 a 0005 bastam para isso. Decisão em aberto D-01 propõe se o T01 congela as oito de uma vez.

## 5. Máquinas de estados

### 5.1 Foto (R1 §2)

| De | Para | Quem | Condição |
|---|---|---|---|
| (nova) | `received` | API | objeto em quarentena e job `sanitize` persistidos na mesma confirmação |
| `received` | `sanitizing` | sanitizador | lease do job obtido |
| `sanitizing` | `sanitized` | sanitizador | objeto tratado gravado e `redacted_sha256` registrado antes de criar o job `detect` |
| `sanitizing` | `privacy_failed` | sanitizador | falha de anonimização; sem inferência e sem URL |
| `sanitized` | `detecting` | detector | lease do job obtido |
| `detecting` | `processed` | detector | detecções gravadas (zero detecções é resultado válido) |
| `sanitizing`, `detecting` | `failed` | worker | erro não recuperável ou tentativas esgotadas (proposta do R1: 5) |
| `sanitizing` | `received` | fila | **[P]** lease expirado devolve ao estado anterior para nova tentativa |
| `detecting` | `sanitized` | fila | **[P]** idem |

Não há saída de `privacy_failed`, `failed` ou `processed` por atualização. Reprocessar cria nova execução (novo `jobs.input_version`, novo `detections.run_id`) sem sobrescrever a anterior. A remoção do original é ortogonal ao estado: `raw_deleted_at` e `raw_expires_at`.

### 5.2 Ocorrência (R1 §2, §3 e §4)

| De | Ação (evento) | Para | Observação |
|---|---|---|---|
| (nova) | sistema | `candidate` | criada pela associação |
| `candidate` | `confirmar` | `confirmed` | |
| `candidate` | sem ação no R1 | `rejected` | ver I-03 |
| `confirmed`, `reopened` | `atribuir` | `assigned` | `reopened → assigned` é **[P]** |
| `assigned` | sem ação no R1 | `in_progress` | ver I-03 |
| `assigned`, `in_progress` | `reportar_reparo` | `repair_reported` | `assigned →` direto segue a sequência do teste do T06 |
| `repair_reported` | `verificar` | `verified_closed` | exige evidência posterior adequada (T06) |
| `verified_closed` | `reabrir` | `reopened` | exige nova evidência (R1 §4) |
| qualquer, exceto `rejected` | `corrigir` | mesmo estado | altera ponto, tipo ou secretaria; incrementa versão |
| qualquer não encerrado | `unir`, `separar` | mesmo estado | preserva eventos, vínculos e evidência; reversível |

Toda transição é um evento append-only com `version = version anterior + 1`, gravado na mesma transação que atualiza `occurrences.version`, sob `SELECT ... FOR UPDATE` da ocorrência. `expected_version` diferente da atual: 409. Transição fora da tabela: 422 **[P]**.

## 6. Catálogo de testes para o T01

Todos com Postgres/PostGIS real local, dois tenants (A e B) e fixtures sintéticas. JPEG gerado pelo teste, digest real.

### 6.1 Contrato

| ID | O que prova |
|---|---|
| CT-01 | O documento OpenAPI é válido e sua versão e digest estão arquivados. |
| CT-02 | As rotas servidas são exatamente os 15 pares método+rota do R1 §3. |
| CT-03 | O exemplo de metadata do R1 é aceito; cada campo obrigatório removido gera 422. |
| CT-04 | Limites de `lat`/`lon`, `accuracy_m` e `speed_mps` negativos, `heading_deg` 360, `seq` negativo, `sha256` malformado e datas sem fuso geram 422. |
| CT-05 | `tenant_id` em qualquer corpo ou query é recusado, e o tenant gravado é o da credencial. |
| CT-06 | Todo erro tem `code`, `message`, `request_id` e não vaza caminho, SQL nem dado pessoal. |
| CT-07 | Foto nova: 202 com `processing_state=received`, `duplicate=false`. |
| CT-08 | Reenvio com mesmo ID e digest: 200 com estado real; existe uma foto e um job. |
| CT-09 | Mesmo ID com digest diferente: 409; o registro original não muda. |
| CT-10 | JPEG acima de 5 MiB: 413. Bytes que não são JPEG, digest que não confere ou imagem acima de 12 MP: 422. |
| CT-11 | Turno: 201 na criação, 200 na repetição; fechamento antes das fotos ainda aceita upload do turno. |
| CT-12 | `limit=201` gera 422; `limit=200` é aceito; percorrer por cursor devolve cada item uma vez, com inserções concorrentes. |
| CT-13 | Evento com `expected_version` antiga: 409. Mesmo `request_id` e mesmo corpo: devolve o evento existente e a versão não muda. |
| CT-14 | `action` fora das oito do R1 ou payload com campo não autorizado: 422. Não existe `PATCH` de status. |
| CT-15 | `/healthz` e `/readyz` respondem sem autenticação e sem dados; `/readyz` devolve 503 com banco fora. |
| CT-16 | Token de dispositivo não acessa rota de usuário, e JWT de usuário não envia foto. |
| CT-17 | Constraints do banco recusam escrita direta de `NaN`, `Infinity`, bbox fora de [0,1], `x_min >= x_max`, confiança 1,5 e estado desconhecido. |

### 6.2 Isolamento com dois tenants

| ID | O que prova |
|---|---|
| ISO-01 | Sem `app.tenant_id` definido, cada papel de aplicação lê zero linhas em toda tabela de domínio. |
| ISO-02 | Com o tenant A definido, `SELECT`, `UPDATE` e `DELETE` não alcançam linhas de B, em toda tabela. |
| ISO-03 | `INSERT` com `tenant_id` de B sob contexto A é recusado pelo `WITH CHECK`. |
| ISO-04 | FK composta: foto de A apontando para turno de B, detecção de A para foto de B e observação de A para ocorrência de B são recusadas. |
| ISO-05 | Dispositivo de A enviando foto para turno de B, ou para turno de outro dispositivo de A, recebe 404. |
| ISO-06 | Dispositivo revogado recebe 401 em token e em upload. |
| ISO-07 | Usuário de A recebe 404 para ocorrência, status de foto e evidência de B. |
| ISO-08 | Listagem, lista do dia, cobertura e CSV de A nunca contêm linha de B, com dados de B na mesma posição geográfica. |
| ISO-09 | Nenhum papel de aplicação tem `BYPASSRLS`, é superusuário ou é dono de tabela. |
| ISO-10 | `lupa_api` e `lupa_worker_detector` não conseguem ler `photos.raw_key`; só o sanitizador consegue. |
| ISO-11 | `claim_job` entrega a cada worker só os tipos do seu papel, e depois do claim o worker só enxerga o tenant do job. |
| ISO-12 | `UPDATE` e `DELETE` em `detections`, `occurrence_events` e `audit_events` falham para todos os papéis de aplicação. |
| ISO-13 | Migrations sobem do zero, descem e sobem de novo, com RLS e grants idênticos ao final. |

Testes de evidência (URL de 60 s, original nunca acessível) e de fluxo completo pertencem ao T06 e ao T08; ficam fora deste catálogo.

## 7. Propostas de alteração de contrato (dependem de decisão do integrador)

Nenhuma das propostas abaixo está no YAML nem nas tabelas da §2. O R1.1 §2 pede registrar cobertura da rota (segmentos percorridos e lacunas) e o §6 pede explicitar estado de privacidade, cobertura e incerteza. As tabelas do R1 não cobrem isso por inteiro.

| ID | Lacuna | Proposta | Impacto |
|---|---|---|---|
| PAC-01 | Cobertura por segmento. `GET /v1/coverage` existe, mas nenhuma tabela guarda trajeto ou lacuna; `shifts.route_id` não aponta para nada. | Tabela `shift_coverage_segments (tenant_id, id, shift_id, seq, path geography(LineString,4326), started_at, ended_at, kind)` com `kind IN ('covered','gap')` e `gap_reason` quando lacuna. Derivada no servidor a partir de fotos consecutivas; lacuna quando a distância entre capturas excede um limiar configurado. `CoverageReport` passa a devolver os segmentos. | A2 (migration, endpoint), A4 (regra), A5 (mapa). |
| PAC-02 | Motivo das lacunas. O app conta descartes por motivo (R1 §4, R1.1 §4), mas o contrato não os transporta, então o servidor não distingue "não passou" de "passou e descartou". | Campo opcional `discard_counts` em `ShiftCloseRequest`, objeto com chaves de domínio fechado (tempo, precisão, qualidade, espaço, velocidade) e inteiros >= 0; coluna `jsonb` em `shifts`. | A1 (envio), A2. |
| PAC-03 | Estado de privacidade explícito. O endpoint de evidência exige "aprovação explícita da anonimização registrada no artefato tratado" (R1 §3) e o R1.1 §2 fala em versão da política e configuração do modelo, mas `photos` não tem campo para isso. Hoje a aprovação seria inferida de `processing_state`. | Colunas em `photos`: `privacy_state IN ('pending','approved','failed')`, `privacy_policy_version`, `privacy_model_version_id`, `privacy_approved_at`; CHECK: `redacted_key` só é não nulo com `privacy_state='approved'`. Expor `privacy_state` em `PhotoStatus` e em `Observation`. | A2, A3 (versão do redator), A6 (auditoria). |
| PAC-04 | Incerteza no contrato. `uncertainty_m` já existe e está exposto; falta dizer como o ponto foi obtido. O contrato interno `PositionEstimate` tem `method`, mas `detections` não guarda. | Coluna `position_method` em `detections` e em `occurrences` (por exemplo: projeção calibrada, ponto de captura, correção humana), exposta na API, para o painel mostrar "estimado" (R1 T05). | A2, A4, A5. |
| PAC-05 | Código de cadastro. `POST /v1/device/enroll` consome código emitido por gestor, mas não há tabela nem rota para emitir, nem rota para revogar dispositivo. | Tabela `device_enrollment_codes (tenant_id, id, code_hash, expires_at, used_at, created_by)` e duas rotas de gestor. | A2, A5, A6. |
| PAC-06 | Ações ausentes. `rejected` e `in_progress` são estados sem ação que leve a eles. | Acrescentar `rejeitar` e `iniciar_atendimento` às ações do evento humano. | A2, A5. |
| PAC-07 | Evidência de reparo pela equipe. O R1 §2 diz que o usuário "insere evidência", mas só o dispositivo envia foto. | Decidir se a evidência humana entra por rota própria (passando pela mesma quarentena e anonimização) ou se só repassagens de veículo servem de evidência no MVP. | A2, A3, A5, A6. |

## 8. Inconsistências encontradas no R1 e no R1.1

| ID | Onde | Problema | Sugestão |
|---|---|---|---|
| I-01 | R1 §3, primeiro parágrafo e tabela | "Todas as tabelas de domínio têm tenant_id, UUID, created_at", mas `municipalities` e `model_versions` não têm `tenant_id`, e `memberships` e `occurrence_observations` não têm `id`. | Declarar as exceções: as duas primeiras são globais; as duas últimas têm chave natural. |
| I-02 | R1 §2 contra §3 | Texto dos estados cita `expires_at`; a tabela tem `raw_expires_at`. A tabela chama o estado de `processing_state`. | Usar `raw_expires_at` e `processing_state`. |
| I-03 | R1 §2 contra §3 | Estados `rejected` e `in_progress` existem, mas as oito ações não incluem rejeitar nem iniciar atendimento. O §4 ainda cita "solicita retorno". O teste do T06 pula `in_progress`. | PAC-06, ou remover `in_progress` do MVP. |
| I-04 | R1 §2, §3, §4 e T06 | Três grafias para o mesmo conceito: estado `repair_reported`, ação `reportar_reparo`, campo `reported_repair_at` (que não existe em `occurrences`), e `Repair_reported` no T06. | Estado `repair_reported`; o instante vem do evento, sem coluna nova. |
| I-05 | R1 §3, exemplo contra tabela | A metadata envia `camera_profile: "front-fixed-v1"` (texto); as tabelas usam `camera_profile_id` (UUID) e `camera_profiles` tem `id` e `version`, sem código textual. | Coluna `code` em `camera_profiles` e resolução `(tenant, code, version)` na API. |
| I-06 | R1 §3 contra §5 | Endpoints falam em "gestor"; os papéis são `municipal_admin`, `reviewer`, `field_operator`, `auditor`. | Trocar "gestor" por `municipal_admin`. |
| I-07 | R1 §3 | `shifts.route_id` e "métricas por rota" não têm tabela de rotas. | Definir rotas (PAC-01) ou tirar `route_id` do v1. |
| I-08 | R1 §3 | `occurrences.assigned_to` não diz a que se refere (usuário, membership ou secretaria). | `user_id` com membership `field_operator` ativa no tenant. |
| I-09 | R1 §3, tabela contra contrato interno | `detections` tem "chave única por execução e ordinal" sem coluna `ordinal`; o contrato interno usa `model_id` e a tabela `model_version_id`; `sanitize` recebe `profile_id: str`. | Coluna `ordinal`; nome único `model_version_id`. |
| I-10 | R1 §3 | `occurrence_events` usa `actor_device/worker` (uma ou duas colunas?) e `timestamp`; `audit_events` usa `occurred_at`. | Duas colunas de ator; `occurred_at` nas duas tabelas. |
| I-11 | R1 §3 | `jobs.state`, `shifts.state`, `occurrence_observations.link_type`, `event_type` e `departments.type` não têm valores enumerados. | Enumerar no T01. |
| I-12 | R1 §3 | `POST /v1/shifts` devolve 201/200 e não define conflito; fotos não definem o caso de mesmo `(shift, seq)` com `photo_id` diferente. | 409 nos dois casos. |
| I-13 | R1 §3 | Evento humano: `request_id` repetido com corpo diferente não tem resposta definida; transição inválida também não. | 409 e 422. |
| I-14 | R1 §3 | `type` em `occurrences` e `class_code` em `detections` nomeiam o mesmo domínio; os valores não estão fixados (R1 usa "buraco/entulho", R1.1 usa "pothole"). | Um nome e uma lista, definidos com o A3. |
| I-15 | R1 §3 | `/v1/day-list` ordena por "proximidade configurada" sem dizer proximidade de quê. | Ponto de referência por secretaria em `settings`. |
| I-16 | R1 §8 contra handoff e R1.1 §6 | R1: o integrador controla contrato e migrations. Handoff manda o A2 "congelar" o schema, e o R1.1 §6 atribui o congelamento a "T01 — API/dados". | A2 propõe; integrador congela. |
| I-17 | R1 §7 T01 | O arquivo final é `docs/protocols/openapi.yaml`; este rascunho está em `docs/protocols/t00/`. | Mover e renomear no congelamento. |

## 9. Decisões em aberto para o integrador

| ID | Decisão |
|---|---|
| D-01 | O T01 congela as oito migrations ou só 0001 a 0005, deixando detecções e ocorrências para revisão com A3 e A4? |
| D-02 | Banco hospedado no Supabase ou PostgreSQL próprio com Supabase só para identidade? Isso define se a RLS usa a variável de sessão desta proposta ou as funções de JWT do Supabase, e se os papéis da §3 são viáveis. |
| D-03 | Forma da credencial do dispositivo (campos de `enroll` e `token`) e duração do token. |
| D-04 | Códigos de classe: português ou inglês; e se ações do evento ficam em português como no R1. |
| D-05 | Formato de `bbox` na query, padrão de `limit`, e conteúdo mínimo de `GET /v1/coverage` enquanto PAC-01 não é decidida. |
| D-06 | Limite de 12 MP e janelas de relógio e de área geográfica ficam só na API ou também como CHECK no banco? |
| D-07 | "Uma detecção não cria duas ordens de serviço ativas" (R1 §4): a PK de `occurrence_observations` permite a mesma detecção em duas ocorrências. Impor `UNIQUE (tenant_id, detection_id)` impede isso, mas obriga `unir`/`separar` a mover vínculos em vez de copiar. Qual das duas? |
| D-08 | Quais das PAC-01 a PAC-07 entram na v1 congelada. |
