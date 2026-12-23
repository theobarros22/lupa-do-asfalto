# Lupa do Asfalto — plano de implementação de engenharia (R1)

> Para os agentes executores: usem subagent-driven-development ou executing-plans, conforme a orquestração do chat. Cada tarefa tem um resultado verificável. Este documento é a referência para a primeira revisão de arquitetura.

**Objetivo** Construir uma solução municipal que captura imagens georreferenciadas ao longo de rotas existentes, protege dados pessoais, detecta problemas de pavimento e descarte irregular, organiza ocorrências e documenta reparos.

**Arquitetura** App Android com captura offline e sincronização, API modular FastAPI, PostgreSQL/PostGIS, armazenamento privado de objetos e worker Python assíncrono por fila transacional no banco. Painel React/MapLibre com revisão humana, tarefas de campo e evidência de antes/depois.

**Stack proposta** Kotlin, AndroidX CameraX, Room, WorkManager, FastAPI/Pydantic, SQLAlchemy/Alembic, PostgreSQL/PostGIS, S3 compatível, Pillow/OpenCV, PyTorch e ONNX Runtime se a paridade for medida, React/TypeScript/Vite/MapLibre, Pytest, Vitest e Playwright. Fixar versões compatíveis em lockfiles após conferir o ambiente.

**Estado** Documento de planejamento. Não houve implementação, criação de repositório, teste de rua ou medição de desempenho nesta revisão. A aprovação comercial, o equipamento e os dados de treinamento continuam pendentes.

## 1. Escopo, portões e decisões

Preservar o plano recebido. A fase comercial investiga 15 municípios, entrevistas, pelo menos três contratos comparáveis no PNCP, preço e modalidade, adesão de frota e parecer jurídico. Uma demonstração descartável, com dados sintéticos ou coleta legitimamente autorizada, pode apoiar reuniões. A eventual carta de intenção não equivale à contratação.

| Fase | Prazo original | Resultado e condição de avanço |
|---|---:|---|
| 0 | Semanas 1–3 | Compromisso escrito com valor e modalidade plausível, economia comparável levantada, comprador e operador identificados. Validação jurídica e comercial. |
| 1 | Semanas 4–7 | Prova técnica da captura, localização, privacidade e classificação em rota independente; custo/km medido. |
| 2 | Semanas 8–15 | MVP utilizável por secretaria, fluxo completo e aceite de operação. Confirmar contrato/ordem de serviço antes do uso operacional contratado. |
| 3 | Semanas 16–27 | Piloto de 3–5 veículos, 4 semanas seguidas de captura estável, confirmação de ocorrências, renovação ou segundo cliente e margem positiva. |
| 4 | Contínua | Escala, classes adicionais, integração 156, otimização de rotas, relatórios avançados conforme demanda. |

Os 27 períodos semanais pressupõem 20 h/semana de trabalho humano. As etapas somam aproximadamente 540 h; agentes podem acelerar programação, mas coleta, rotulagem, avaliação e negociação têm prazos físicos. As datas são relativas ao aceite da fase zero.

### Requisitos do produto

- R1. Capturar JPEGs em distância configurável, GPS e dados mínimos de qualidade. Iniciar e encerrar turno com uma ação explícita em veículo parado.
- R2. Manter fila durável offline e reenviar sem duplicar registros. Usar Wi-Fi por padrão.
- R3. Anonimizar imagem antes de inferência, painel, treinamento ou exportação; falha bloqueia a publicação.
- R4. Classificar buraco e entulho; tampas, caixas de captação, manchas, poças, sombras e remendos são negativos difíceis ou rótulos auxiliares no treino.
- R5. Localizar a ocorrência com incerteza explícita e permitir corrigir o ponto no mapa.
- R6. Consolidar passagens repetidas sem apagar a evidência original tratada nem unir problemas vizinhos de maneira irreversível.
- R7. Lista diária explicável por secretaria, confirmação/correção, atribuição, reparo e evidência posterior.
- R8. Separação por município desde a primeira migração; perfis, MFA para acesso humano, rastreabilidade e CSV.
- R9. Medir cobertura, qualidade de captura, custo/km, taxa de revisão e tempo de reparo.
- R10. Interfaces em português do Brasil, painel responsivo, acessível e utilizável em campo.

Deixar para fases posteriores alertas em tempo real, reconhecimento de indivíduos, fiscalização automatizada, multas, assistente de IA, integração 156, novos tipos, iOS e roteirização ótima por múltiplas equipes. O MVP oferece apenas sugestões e evidências para decisão humana.

### Riscos de engenharia que alteram o plano recebido

| Risco | Consequência | Decisão R1 |
|---|---|---|
| GPS mede a câmera em movimento | Posição incorreta do buraco, falsa união de ocorrências | Salvar GPS e direção da captura; estimar posição do objeto apenas após calibração; revisão e incerteza explícitas. |
| Foto a cada 20 m pode perder buracos pequenos | Recall irreal mesmo com detector excelente | Comparar 5, 10, 20 m e extração de quadros a partir de captura autorizada, com mesma rota e custo medido. |
| Câmara em segundo plano | Android interrompe turno após permissões/reinício | Serviço foreground iniciado pelo motorista com app visível; diagnóstico e retomada explícita. |
| Falha na anonimização | Exposição de terceiros | Quarentena inacessível por usuários comuns; worker dedicado, bloqueio por falha, auditoria amostral. |
| Ausência de detecção posterior | Falsa indicação de reparo | Verificar cobertura, qualidade e ponto de vista e exigir confirmação humana no MVP. |
| Identificação duplicada | Ordens de serviço redundantes | Busca por município, classe, distância e direção; rejeição de ambiguidades; histórico de união/separação. |
| Isolamento postergado | Vazamento entre municípios e dívidas estruturais | tenant_id obrigatório, chaves compostas e testes RLS desde o início. |
| Custo para armazenar tudo | Nuvem e revisão crescem com fotos | Original efêmero; retenção diferenciada para descartáveis, evidências e metadados. |
| Treino contaminado por frames próximos | Precisão aparentemente alta | Separar por grupo de rota e dia, manter teste lacrado. |

## 2. Arquitetura lógica

```mermaid
flowchart LR
  A["Android / câmera + GNSS"] --> B["Room + arquivo privado"]
  B -->|"upload autenticado / Wi-Fi"| C["FastAPI ingestão"]
  C --> Q["Bucket de quarentena privado"]
  C --> D[("PostgreSQL + PostGIS")]
  D --> W["Worker: anonimização"]
  Q --> W
  W -->|"JPEG tratado"| S["Bucket tratado privado"]
  W --> D
  S --> M["Worker: detecção + posição"]
  M --> G["Deduplicação + prioridade"]
  G --> D
  P["React + MapLibre"] -->|"JWT MFA / API"| C
  C -->|"URL assinada após autorização"| P
  P -->|"revisão e reparo assistido"| C
  D --> N["Dataset tratado e autorizado"]
  N --> T["Treino offline / avaliação"]
  T -->|"modelo aprovado e versionado"| M
```

Na implantação de piloto usar um processo API e um processo worker, ambos no mesmo projeto Python, com dependências comuns e permissões de banco e storage distintas. O worker pode ser acordado por agendamento; anonimização e remoção do original devem ocorrer cedo o suficiente para respeitar o prazo de quarentena. Lote noturno é opção para inferência de zeladoria, não obrigação para privacidade. O fluxo local de testes usa PostGIS e storage compatível isolados, com fixtures sintéticas.

### Fluxo e estados

1. App registra turno com UUID local, identidade do dispositivo e versão de perfil de câmera. Registra captura somente em deslocamento suficiente e condições configuradas. O timestamp do frame e do GPS não são presumidos iguais.
2. App escreve JPEG em arquivo temporário privado e move atomicamente após hash SHA-256; transação Room cria a entrada. Na recuperação, identifica arquivos órfãos e entradas ausentes.
3. API recebe metadados e JPEG em streaming com limite. Confere autenticação e escopo, digest, magic bytes, limite de pixels e decode. Salva original em quarentena privada. Confirma ao dispositivo somente depois de objeto e tarefa persistidos. Mesmo ID/digest retorna estado existente; ID com conteúdo divergente retorna 409.
4. Worker busca tarefa com lease e tentativa em Postgres. Decodifica sob limite, remove EXIF e metadados e aplica borrão expansivo. Falha gera estado privacy_failed, sem inferência ou URL. Escrita do objeto tratado, atualização de hash e estado sucedem antes de programar detecção. Remoção do original por tarefa idempotente e lifecycle.
5. Detector analisa JPEG tratado, produz caixas normalizadas, scores e versão. Estima localização e qualidade, guarda detecções imutáveis. Modelo retorna no máximo as classes permitidas, valida formato, número finito, limites e tamanho.
6. Deduplicador associa candidatos somente no tenant e em janela espacial e temporal. Em caso incerto, cria candidato para revisão humana. A prioridade é calculada por regra versionada, com fatores e justificativa.
7. Painel lista ocorrências, imagens tratadas, rota e histórico. Usuário confirma ou corrige, associa secretaria, marca atendimento e insere evidência. Repassagens geram candidatos a confirmação de reparo.
8. Revisões entram em dataset de imagens tratadas com licença e consentimentos/base documental aplicáveis à finalidade. Modelo só substitui anterior após avaliação congelada; rollback de modelo conhecido.

Estados de foto: received → sanitizing → sanitized → detecting → processed; privacy_failed e failed são estados de erro com códigos. Reprocessamento inicia nova execução sem sobrescrever versão anterior. Para raw usar campos próprios raw_deleted_at e expires_at. Estados de ocorrência: candidate → confirmed → assigned → in_progress → repair_reported → verified_closed; rejected leva candidato à revisão encerrada; reopened reabre problema verificado com nova evidência. Transições são eventos append-only com versão e ator. Não apagar histórico na interface.

## 3. Contrato de dados e API

### Entidades e integridade

Todas as tabelas de domínio têm tenant_id NOT NULL, UUID, created_at UTC; referências compostas (tenant_id, id) validam que pai e filho pertençam ao mesmo município. Datas de captura e evento em timestamptz, WGS84 longitude/latitude, distâncias em metros. PostgreSQL gera identidade de eventos e constraints; migrations revisadas separadamente.

| Tabela | Campos e restrições principais |
|---|---|
| municipalities | id, name, timezone, settings (perfil/limites), active |
| departments | tenant_id, id, name, type |
| memberships | tenant_id, user_id, department_id opcional, role, active; unique por atribuição |
| devices | tenant_id, id, public_id, key_hash, camera_profile_id, last_seen_at, revoked_at |
| shifts | tenant_id, id, device_id, started_at, ended_at, state, route_id |
| photos | tenant_id, id, shift_id, device_id, seq, captured_at, gps_at, capture_point geography(Point,4326), accuracy_m, heading_deg, speed_mps, camera_profile_id, width, height, sha256, raw_key, redacted_key, redacted_sha256, processing_state, raw_expires_at, raw_deleted_at; unique (tenant_id,id) e (tenant_id,shift_id,seq); FK composta garante que device_id pertence ao turno e ao tenant |
| model_versions | id, task, artifact_digest, data_manifest_digest, config_hash, license_ref, metrics, approved_at, active |
| detections | tenant_id, id, photo_id, model_version_id, run_id, class_code, bbox, confidence, candidate_point geography, uncertainty_m, quality_flags; chave única por execução e ordinal |
| occurrences | tenant_id, id, department_id, type, status, estimate_point geography, uncertainty_m, priority, priority_factors, priority_version, version, first_seen_at, last_seen_at, assigned_to |
| occurrence_observations | tenant_id, occurrence_id, detection_id, link_type, linked_at, actor; unique por ocorrência/detecção |
| occurrence_events | tenant_id, id, occurrence_id, event_type, actor_user_id opcional, actor_device/worker, before_json, after_json, reason, request_id, version, timestamp |
| jobs | tenant_id, id, job_type, target_id, input_version, state, attempts, next_run_at, lease_until, lease_token, error_code; unique (tenant_id,job_type,target_id,input_version) |
| audit_events | tenant_id, id, actor_type, actor_id, action, object_type, object_id, request_id, occurred_at, outcome |
| camera_profiles | tenant_id, id, version, orientation, FOV/intrinsics, mounting_height_m, pitch, resolution, calibration_report_hash |

Constrain accuracy/velocidade para finito e não negativo; confiança e cada coordenada de caixa em [0,1]; x_min<x_max, y_min<y_max. GiST em capture_point/candidate_point/estimate_point; índice (tenant_id,type,status,last_seen_at), fila (state,next_run_at), e eventos (tenant_id,occurrence_id,version). Transações garantem versão única por ocorrência.

### Endpoints v1

| Método e rota | Escopo / semântica |
|---|---|
| POST /v1/device/enroll | código de uso único, emitido por gestor, validade curta; troca por identidade revogável |
| POST /v1/device/token | credencial dispositivo, token curto restrito ao tenant/dispositivo |
| POST /v1/shifts | device; registra ID local idempotente; 201 ou 200 |
| POST /v1/shifts/{id}/close | device proprietário; pode chegar antes de fotos em fila; aceita uploads daquele turno |
| POST /v1/photos | device proprietário; multipart metadata + JPEG, hash; 202 novo, 200 duplicata, 409 conflito |
| GET /v1/photos/{id}/status | device proprietário ou usuário autorizado; ids e estado, sem original |
| GET /v1/occurrences?bbox=&status=&department=&limit=&cursor= | papel autorizado e tenant; limite máx. 200; cursor estável |
| GET /v1/occurrences/{id} | ficha, observações, histórico paginado |
| POST /v1/occurrences/{id}/events | ação autorizada, expected_version, request_id, reason, campos permitidos; 409 concorrência |
| GET /v1/occurrences/{id}/evidence/{photo_id} | valida vínculo/tenant/papel e aprovação explícita da anonimização registrada no artefato tratado; URL tratada expira em 60 s |
| GET /v1/coverage | turnos/trajetos com qualidade, métricas por período e rota |
| GET /v1/day-list | prioridade, departamento e ordenação por proximidade configurada |
| GET /v1/exports/occurrences.csv | papel gestor/auditor, filtros e auditoria, proteção contra fórmulas |
| GET /healthz, /readyz | saúde sem dados pessoais e sem segredos; readiness testa DB e dependências essenciais |

Exemplo de metadata de captura (valores sintéticos):

```json
{
  "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7a",
  "shift_id": "e7ad652a-2197-48c3-ac65-7d91d5ce6911",
  "seq": 42,
  "captured_at": "2026-12-07T14:25:10.123Z",
  "gps_at": "2026-12-07T14:25:10.000Z",
  "position": {"lat": -23.5505, "lon": -46.6333, "accuracy_m": 6.2},
  "speed_mps": 8.2,
  "heading_deg": 125.0,
  "camera_profile": "front-fixed-v1",
  "image": {"width": 1920, "height": 1080, "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}
}
```

O digest acima é ilustrativo, o teste gera o digest dos bytes reais. API rejeita campo tenant_id do cliente ou deriva exclusivamente da identidade autenticada. Limites iniciais 5 MiB comprimidos, 12 MP decodificados, tolerância de relógio e intervalo geográfico configuráveis. Erros JSON: code, message, request_id; sem caminhos, SQL ou dados pessoais. Resposta 202 contém photo_id, processing_state=received e duplicate=false. 200 duplicado mostra estado real; cliente não encerra upload até receber confirmação durável. 401/403 conforme autenticação/permissão; 404 quando objeto não pertence ao escopo; 413 limite; 422 schema/conteúdo; 429 rate limit; 503 indisponibilidade recuperável.

Evento humano: {request_id, expected_version, action, reason, payload}; confirmar/corrigir/atribuir/reportar_reparo/verificar/reabrir/unir/separar possuem payload validado e campos autorizados. Se request_id já registrado com mesmo corpo, retornar evento existente. Não aceitar alteração direta de status por PATCH genérico.

### Contratos internos

```python
# Assinaturas de referência para implementação, Python 3.12+
sanitize(jpeg: bytes, profile_id: str) -> SanitizedImage
detect(redacted_jpeg: bytes, model_id: str) -> list[Detection]
estimate_position(capture: CaptureMetadata, box: BoundingBox,
                  calibration: CameraCalibration) -> PositionEstimate
associate(tenant_id: UUID, detection_id: UUID) -> AssociationDecision
score(factors: PriorityFactors, weights: PriorityWeights) -> PriorityResult
claim_job(worker_id: str, now: datetime) -> JobLease | None
complete_job(lease: JobLease, result: JobResult) -> None
fail_job(lease: JobLease, code: str, retryable: bool) -> None
```

SanitizedImage possui JPEG tratado, hash, boxes ocultadas (internas), profile_id e flags. Detection contém class_code, confidence, bbox normalizada, model_id e ordinal. PositionEstimate contém lat/lon opcionais, uncertainty_m, method e quality_flags. PriorityResult contém score 0..100, component_scores, reason e weights_version. JobLease contém job_id, lease_token imprevisível, attempts e expires_at.

A fila usa SELECT FOR UPDATE SKIP LOCKED para selecionar pendentes ou leases expirados; marca running e commit antes da inferência. Timeout ou lease expirado possibilita retomada. Completar exige token atual. Saídas idempotentes com chaves de unicidade e associação de execução. Se falhar entre objeto e DB, job de reconciliação limpa órfãos por política de retenção; se falhar entre persistência DB e subida, retry não confirma antes de objeto íntegro. Limitar tentativas (proposta 5) e backoff, expor failed ao operador, manter um mecanismo explícito de reprocessamento.

## 4. Captura, geolocalização e inteligência artificial

### Android

App de uma tela: status de permissões, turno, GPS, quantidade na fila, espaço, último envio, temperatura/alertas e botão iniciar/encerrar. Para piloto, aparelho e suporte fixos com calibração registrada, carregador e aviso visível de captura. Não captar áudio nem usar reconhecimento de pessoas.

Android 14+ exige tipos e permissões de foreground service para câmera/localização; iniciar a partir de activity visível com permissões runtime, notificação persistente e ação de parar. Sem presumir reinício automático da captura após reboot/process death. WorkManager com NetworkType.UNMETERED para sincronizar, retry exponencial e trabalho único por dispositivo; Room é a fonte durável da fila. [Serviços Android](https://developer.android.com/develop/background-work/services/fgs/service-types), [WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work).

Registrar último GPS válido, precisão horizontal, fonte, heading/speed e timestamp monotônico quando disponível. Gate inicial distância ≥ 20 m desde foto válida, velocidade ≥ 5 km/h, precisão ≤ 15 m e fix recente ≤ 2 s. Testar variações e adaptar. Ao descartar, incrementar contador por motivo para revelar lacunas. Backpressure com teto inicial 8 GB de spool (a confirmar no aparelho); nunca apagar silenciosamente item ainda em fila. Pausar captura e alertar quando atingir limite e testar falta de espaço, superaquecimento, suspensão, Wi-Fi/4G, reboot, relógio errado, permissão revogada.

### Localização do objeto

Calibrar cada kit em área segura com alvos de distância e posição conhecidos; guardar intrínsecos, inclinação, altura e resolução. Proposta de método inicial: raio da câmera que passa por centro inferior da caixa e interseção com plano aproximado do piso, transformar deslocamento local pela direção do veículo e posição GNSS. Para entulho lateral, tratar projeção como aproximação; quando heading inválido, imagem oculta, terreno irregular ou incerteza elevada, mostrar localização de captura como estimativa e solicitar correção. Limitar alcance a faixa calibrada. A localização inicial não sustenta medição precisa de profundidade ou gravidade física.

Bancada: ao menos 30 pontos controlados, rotas em sentidos diferentes e dias distintos; registrar erro horizontal mediano e P90, precisão GNSS e erro de referência. Meta proposta: mediana ≤ 5 m, P90 ≤ 12 m na amostra elegível; relatório deve mostrar taxa de pontos elegíveis, pois exclusão de extremos pode inflar resultado. Se não cumprir, usar ocorrência aproximada/revisão e raio de dedup adaptativo; não afirmar que ponto é exato. O resultado de geolocalização não substitui visita de equipe.

### Benchmark de modelos e dataset

EgoBlur é candidato para rostos/placas; projeto declara Apache 2.0 para modelos. Validar licenças dos artefatos exatos, pesos e dependências e medir em imagens da câmera real, incluindo placas pequenas, diferentes ângulos, reflexos e pouca luz. Aplicar expansão de caixas e recodificação; renderizar testes de vazamento. Se o modelo não localizar todos os identificadores, ampliar etapa de defesa e bloquear publicação da amostra afetada. 0 vazamentos em 500 fotos é gate amostral, não garantia de risco zero em produção. [EgoBlur](https://github.com/facebookresearch/EgoBlur).

Benchmark inicial do detector: RF-DETR Nano/Small com pesos Apache 2.0 elegíveis; comparador RT-DETR ou YOLOX após validação de licenças de código/pesos. Selecionar modelo por precisão/recall de rota, custo, latência, memória e possibilidade de implantação, sem depender de benchmark genérico. RF-DETR diferencia licenças por variante; conferir a versão exata. [RF-DETR](https://github.com/roboflow/rf-detr), [Licenças dos modelos](https://roboflow.com/model-licenses/rf-detr).

RDD2022 é candidato de pré-treino de pavimento, não fonte para entulho nem evidência de representatividade brasileira. Antes de usar, manifestar origem, licença, permissão de tratamento, split, hash e atribuição; avaliação jurídica do dataset e derivados. Se houver dúvida, testar com dados próprios autorizados. [RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector).

1. Coletar dados de entorno autorizado com condições variadas e perfil de câmera registrado.
2. Triar e anonimizar antes de rotulagem. Rotular 2.000–3.000 fotos (meta inicial), com guideline ilustrado e revisão de 10% por segunda pessoa.
3. Registrar negativos difíceis e caixas verdadeiras: buraco, entulho; distinguir remendo, poça, tampa e sombra nos negativos ou taxonomia auxiliar.
4. Separar por rota/corredor e dia, evitando sobreposição geográfica entre treino e teste. Sugestão 70/15/15 em grupos, após avaliar equilíbrio de classes; se houver poucas rotas, obter mais rotas independentes.
5. Preservar manifesto imutável do teste. Calibrar threshold apenas no validation set, depois rodar teste lacrado. Contar por classe, com IoU ≥ 0,5 e pareamento 1:1; reportar precision=TP/(TP+FP), recall=TP/(TP+FN), AP50, falsos por km, recall de ocorrência (inclui falhas de captura) e intervalos/denominadores. Não confundir AP com precisão no threshold.
6. Selecionar o modelo que cumprir metas de qualidade com menor custo total; guardar config, seed, ambiente, pesos e digests. Comparar PyTorch e ONNX apenas se necessário para custo e paridade.
7. Lote de treino seguinte usa revisões humanas tratadas, com aprovação. Rollback ao modelo anterior por digest; não alterar histórico das detecções.

### Associação de ocorrências e confirmação de reparo

Consulta espacial usa PostGIS geography e ST_DWithin em metros, filtrada por tenant, classe, estado e tempo. Raio inicial 8 m só após teste de localização; ajustar por incerteza do ponto e via/sentido, e não mesclar se surgirem múltiplos candidatos próximos sem evidência suficiente. [ST_DWithin](https://www.postgis.net/docs/ST_DWithin.html).

Atribuir pelo melhor candidato se houver único inequívoco e qualidade de GPS/posição suficiente. Para cruzamentos, vias paralelas, duas cavidades próximas e entulho que se move, abrir revisão. Serializar associação por tenant/classe ou chave espacial com transação/lock na primeira versão; medir contenção. Merge e split preservam eventos, links e evidência. Uma detecção não cria duas ordens de serviço ativas.

Peso inicial sugerido prioridade = 35 gravidade + 20 classe/via + 15 proximidade equipamento público + 20 idade + 10 reincidência, cada fator 0..1, arredondado para inteiro. Configuração por município, soma obrigatória 100 e versão auditada; fatores ausentes têm estado desconhecido explícito (usar neutro no piloto e sinalizar). Idade cresce linearmente até 30 dias; reincidência saturada em três observações confirmadas; proximidade e tipo de via exigem dado confiável ou desconhecido. Gravidade inicialmente classificação visual humana/indicador de tamanho aparente, com motivo de revisão. Prioridade não é instrumento de multa ou sanção.

Verificação de reparo: uma observação posterior de mesma área, direção/visibilidade adequadas, após reported_repair_at e sem detecção relevante cria candidato a verificação, nunca fechamento isolado. Operador compara antes/depois tratados, confirma, rejeita ou solicita retorno. Ocorrência reaberta registra nova evidência e versão.

## 5. Segurança, privacidade e operação

- Usuário humano por Supabase Auth, MFA/AAL2 exigido no piloto pela API e/ou políticas RLS correspondentes. Papéis: municipal_admin (seu município), reviewer (secretaria), field_operator (atribuídas), auditor (somente leitura dentro do tenant). Suporte técnico: acesso mínimo, auditado e temporário quando contratado; nenhuma conta de suporte vê raw por padrão.
- API valida JWT issuer, audience, exp, assinatura e membership ativa; autorização de objeto em toda rota. Não confiar em tenant/role passado por UI ou user_metadata. Usar RLS e papéis restritos, sem service role genérica nas requisições normais. Testar duas cidades inclusive exports, signed URLs, joins, busca e mutações. [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security).
- Dispositivo cadastrado por código de uso único, token curto, revogação, limite de lote e rate limit. Segredos no Android Keystore; spool em armazenamento interno privado criptografado conforme avaliação, chaves e limpeza. Nenhum segredo fixo de servidor no APK.
- TLS; buckets privados e sem ACL pública; permissões distintas para captura, anonimização, inferência e painel. Object keys aleatórias por tenant; sem nome do motorista ou coordenadas em URL pública. Apenas worker sanitizador lê raw, exceto acesso de incidente documentado e limitado. Remover EXIF e metadados; validar magic bytes, MIME, tamanho, limites de decode e campos. Tratar decompression bombs e path traversal.
- Política inicial proposta a confirmar com controlador: originais excluídos após anonimização e retenção máxima de 24 h no servidor; fila offline com prazo e limite operacionais definidos; descartáveis tratados sem ocorrência por 30 dias; evidência de ocorrência até 12 meses ou obrigação contratual; logs de auditoria 12 meses e backups 7–30 dias. Expirar referências e objetos com reconciliação; não aplicar política a cegas se houver preservação legal. Atentar para objetos versionados e backups; não fazer backup normal do bucket raw.
- Dados tratados ainda podem conter elementos pessoais; proteger como dados operacionais. Contrato deve definir finalidade, controlador/operador, suboperadores, propriedade, retenção, canal dos titulares e publicação. Consultar encarregado/jurídico para bases legais, conflito de interesse, avaliação de impacto e transferências internacionais. Revisão e uso de treino exigem finalidade e direitos documentados. Nenhum uso de dados ou mapas para vigiar pessoas. [LGPD](https://planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm).
- Incident response: bloquear acesso, registrar escopo, preservar evidências permitidas, comunicar controlador imediatamente e seguir obrigações de comunicação aplicáveis. A ANPD indica prazo geral de 3 dias úteis para incidentes que possam trazer risco/dano relevante; avaliar regras específicas. [ANPD](https://www.gov.br/anpd/pt-br/anpd/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis).
- Log estruturado request_id, job_id, event type, tenant pseudonimizado em observabilidade; nunca JPEG, URL assinada, token, senha, placas ou rosto em logs. Revisar dependências, SBOM, vulnerabilidades e segredo no CI. Corrigir falhas críticas/altas pertinentes antes de piloto.
- Restore testado, migrações reversíveis quando possível, backup diário banco, registro de versões de imagem/ML. Ambientes dev, staging e produção separados; fixtures sintéticos no CI.
- API e worker em contêiner gerenciado, DB em região São Paulo se disponível e contratos aprovados; storage privado na região compatível. Tiles de provedor autorizado para uso comercial, atribuição e cache conforme licença. Cópia local de evidência só por finalidade controlada.

## 6. Organização do repositório e módulos

Estrutura alvo após aprovação da Fase 1. Só criar os arquivos quando a tarefa precisar deles. Projeto local sugerido E:/PROJETOS/lupa-do-asfalto, escolhido porque J estava indisponível e E possui espaço. Esta pasta contém somente a documentação nesta revisão; conferir path e espaço antes de clonar/criar código.

```
lupa-do-asfalto/
  AGENTS.md
  README.md
  .gitignore
  .env.example
  compose.yaml
  docs/
    superpowers/plans/
      lupa-do-asfalto-r1.md
      lupa-do-asfalto-handoff-r1.md
    adr/                  # decisões com evidência, licença e alternativas
    protocols/            # OpenAPI, taxonomia, captura e avaliação
    reports/              # métricas agregadas, sem mídia pessoal
    checkpoints/         # branch, commits, estado e próximos passos
  app/
    settings.gradle.kts
    app/src/main/.../
      capture/           # CaptureService, GPS, distâncias e câmera
      storage/           # Room, spool, estados e manutenção
      sync/              # WorkManager, HTTP e autenticação de aparelho
      ui/                # turno e saúde
  api/
    pyproject.toml
    lupa/                 # pacote Python da API
      main.py
      auth.py
      db.py
      ingest.py
      shifts.py
      occurrences.py
      evidence.py
      reports.py
      schemas.py
      settings.py
    migrations/
    tests/
  pipeline/
    worker.py
    jobs.py
    privacy.py
    detector.py
    geo.py
    association.py
    priority.py
    evaluation/
      manifest.py
      metrics.py
      benchmark.py
    tests/
  painel/
    package.json
    src/
      api/
      auth/
      features/map/
      features/occurrences/
      features/review/
      features/field/
      features/reports/
    tests/
  .github/workflows/ci.yml
```

O pacote Python da API reside em api/lupa/. api e pipeline compartilham schemas e contratos Python sem mover domínio para frontend. Tipos do painel são derivados de OpenAPI versionada por geração reprodutível. Não publicar datasets, modelos sem licença ou fotografias no git. Fixar dependências e pesos por hash externo. Ignorar graphify-out/ local em .git/info/exclude; também ignorar .env, dumps, logs, mídia de campo, caches e chaves. Comandos de revisão seguem RTK. Repositório remoto e visibilidade precisam da decisão do Theo antes de publicar; agentes podem trabalhar em repo local após o gate.

## 7. Plano das tarefas, dependências e testes

Cada item inclui contrato consumido/produzido e teste concreto. Para cada bloco executor: primeiro crie teste que reproduza o comportamento esperado, execute e confirme falha adequada, escreva código mínimo, rode teste e regressões, revise segurança, registre commit. Os tipos de testes abaixo são especificações executáveis a transformar nos testes do módulo, sem depender de detalhes de implementação ainda inexistentes.

### T00 — Preparação e validação comercial/documental (sem código de produto)

- [ ] Registrar no checkpoint gate 0 status, responsável, decisão e evidência. Não inventar carta, custo, contrato ou autorização.
- [ ] Planejar kit/rotas de captura e coleta sob regras de privacidade. Conferir dados próprios permitidos, equipamento, armazenamento, disponibilidade, interesse do município e preço de contratos comparáveis.
- [ ] Preparar checklist base e guia de entrevistas no próprio documento comercial recebido; elaborar cálculo unitário por veículo e km com dados medidos quando existirem.
- [ ] Obter aceite de passagem à Fase 1 conforme portão. Se gate ainda não ocorreu, agentes entregam especificações, contratos, fixtures sintéticas de planejamento e perguntas de validação, sem piloto ou cobrança.

### T01 — Bootstrap e contratos (semana 4; depende gate 0)

Arquivos: AGENTS.md, README.md, .gitignore, .env.example, compose.yaml, api/pyproject.toml, api/lupa/{settings,main,schemas,db}.py, migrations/, docs/protocols/openapi.yaml, CI, api/tests/test_contracts.py.
- [ ] Confirmar repo e branch, Graphify report; se novo, graphify update . após bootstrap sem LLM. Registrar versões/ferramentas e scripts de instalação no disco de dados, sem dependências globais sem necessidade.
- [ ] Validar PostGIS e storage local segregado e health endpoints. Testar migrations do zero, downgrade/recuperação e constraints tenant.
- [ ] Definir Pydantic de metadata e eventos conforme §3, OpenAPI, fixtures com JPEG criado por teste e hash real. Validar bounds de lat/lon, UTC, bbox, IDs, dados malformados, limites.
- [ ] Rodar Pytest, auditoria de dependências, secrets e lint. Arquivar contrato v1 digest; abrir branches por agente depois de integração do contrato.
Aceite: API inicial em ambiente local; dois tenants isolados em teste; OpenAPI versionada; nenhum segredo publicado.

### T02 — Spool, captura e sincronização Android (semanas 4–5; paralelo a T03 após contratos)

Arquivos app/.../capture, storage, sync, ui, app/src/test e app/src/androidTest.
- [ ] Implementar módulo Kotlin puro DistanceGate(receivedFix, lastCapture, config): validar precisão, velocidade, tempo e distância Haversine; teste 0/19/20/21 m com tolerância e GPS velho. Distância referenciada à última captura válida.
- [ ] Registrar entidade Room e estados pending/uploading/acked com arquivo atômico e SHA256; teste de morte do processo entre salvar arquivo e registrar fila; recuperar uploading para retry sem trocar photo_id.
- [ ] Adicionar CameraX em foreground lifecycle, permissões e UI. Teste em aparelho físico, sem operar interface ao dirigir. Ensaiar início, captura, encerramento, permissão revogada, reboot e bloqueio de tela.
- [ ] Criar WorkManager único por dispositivo com envio não tarifado e retry; teste em mock server com 503/timeout depois de gravação remota, 200 duplicado, 409 conflito e 401 reenrollment. Não perder JPEG até ACK.
- [ ] Medir bateria, temperatura e volume com execução real controlada.
Aceite: 10 km controlados, GPS e timestamps correlacionados, relatório de descarte, desligamento de conexão sem perda e recuperação. Registro de rotas com dado protegido.

### T03 — Ingestão e jobs (semanas 4–5; paralelo a T02, T04)

Arquivos api/lupa/{auth,ingest,shifts,db,schemas}.py, migrations, pipeline/jobs.py, testes api/tests/test_ingest.py e pipeline/tests/test_jobs.py.
- [ ] Auth de dispositivo e endpoint de turno idempotente; fixture dois tenants, token revogado e device que tenta outro shift. Validar 401/404.
- [ ] Multipart streaming e validação, digest, limites, objeto privado, DB com job. Testar reenvio concorrente com mesmo UUID/digest produz uma foto e um job; digest divergente 409; JPEG inválido ou grande 422/413.
- [ ] Implemente claim/complete/fail com lease, unicidade e backoff. Forçar queda após claim; lease expirado deve ser reprocessado; tentativa antiga não finaliza tentativa nova.
- [ ] Validar upload parcialmente salvo, reconciliação de órfãos e confirmação de ACK. Testes com storage simulado e Postgres real local separado.
Aceite: toda entrada recebe resposta coerente, upload repetido é seguro, todo registro recebido possui objeto íntegro e tarefa ou falha observável.

### T04 — Privacidade, detecção e benchmark (semanas 5–7; usa fixtures T01 e integra T03)

Arquivos pipeline/{privacy,detector,worker}.py, evaluation/{manifest,metrics,benchmark}.py, docs/protocols/{labeling,privacy,benchmark}.md e pipeline/tests/.
- [ ] Implementar saída JPEG tratada com remoção de EXIF e regiões mascaradas. Teste determinístico usa boxes simuladas e pixels sintéticos; checar máscara, limite e ausência de GPS EXIF. Detector/ops real entra após verificação de pesos e licença.
- [ ] Testar falha do sanitizador bloqueia detect e URL; replay idempotente; fixture privacy_failed continua inacessível; verificar exclusão de raw/expiração e retries. Usar storage separado.
- [ ] Criar manifest por rota/dia e sha; assert interseção de grupos e imagens entre train/validation/test vazia. Implementar métrica TP/FP/FN por pareamento; teste ouro TP=4 FP=1 FN=2 → precisão 0,8 e recall 2/3.
- [ ] Medir seleção de blur e detector em mesma bancada; comparar variantes com threshold congelado. Analisar recall de cobertura e erros de confusão. Registrar taxa de falsos por km, latência P50/P95, memória, throughput, custo e licenças.
Aceite: evidência anonimizada e pipeline completo, 500 auditorias manuais sem identificador legível, avaliação teste por rota congelado, métricas calculadas sem ficção. Gate de fase: precisão por buraco ≥80%, recall ≥60%, e custo/km medido; relatar entulho à parte, qualidade de localização e cobertura.

### T05 — Geolocalização e deduplicação (semanas 6–9; calibração em paralelo com T04; associação após T03)

Arquivos pipeline/{geo,association}.py, migrations, docs/protocols/calibration.md, pipeline/tests/test_geo.py e test_association.py.
- [ ] Implementar estimativa e flags; teste alvo a 10 m, heading 0/90°, reprojeção e coordenada fora de alcance, incerteza desconhecida e orientação inválida. Guardar raw GPS separado da posição estimada.
- [ ] Comparar trajetos 5/10/20 m, erro de referência e taxa de elegibilidade; revisar limiar de associação.
- [ ] Consulta ST_DWithin em metros isolada por tenant, classe, estado. Testar 7,9 m e 8,1 m, duas cidades na mesma posição, cruzamento, baixa qualidade e candidatos concorrentes. Ambíguo → revisão.
- [ ] Implementar associação transacional e eventos merge/split. Testar dois workers associando ao mesmo tempo, repetição da mesma detecção e rollback. Guardar fotos anteriores e posteriores.
Aceite: relato de erro espacial e parâmetro justificados, ocorrência repetida por duas passagens consolida corretamente, duas ocorrências próximas permanecem separáveis. O painel apenas mostra ponto estimado quando qualidade não permite certeza.

### T06 — Prioridade, fluxo de trabalho e API de ocorrência (semanas 8–10; depende T05)

Arquivos pipeline/priority.py, api/lupa/{occurrences,evidence,reports}.py, migrations, api/tests/test_workflow.py, pipeline/tests/test_priority.py.
- [ ] score determinístico ponderado: todos 0→0; todos 1→100; alteração de peso inválida rejeitada; fator desconhecido explícito.
- [ ] Implementar transições e expected_version. Testar confirmar candidato, atribuir, reportar reparo, verificar com evidência posterior, e reabrir. Repair_reported sem evidência adequada não permite verify.
- [ ] Testar alterações concorrentes: uma atualiza v3 para v4, outra com v3 recebe 409. Repetição por request_id devolve evento existente e não incrementa versão.
- [ ] Listagem paginada, bbox, filtros por secretaria, links tratados. Testar URL de outro tenant retorna 404, raw nunca acessível e link expira.
Aceite: API cobre fluxo do painel, estado pode ser reconstruído por eventos, prioridade explicável e autorização por papel.

### T07 — Painel e interface de campo (semanas 11–13; mock OpenAPI em paralelo com T03, integração após T06)

Arquivos painel/src/{api,auth,features/*}, painel/tests/.
- [ ] Implementar mapa com filtros por secretaria/status, legenda, fila e ficha lateral; desktop e celular; ponto estimado e incerteza visível. Dados sintéticos explicitamente identificados, sem métricas fictícias em ambiente real.
- [ ] Registrar fluxo de confirmação/correção, atribuição, reporte e histórico, antes/depois em pares tratados, estados carregando/vazio/erro e 409 com recarga do registro.
- [ ] Adicionar lista do dia, mapa e exportação autorizada, cards de cobertura e ocorrências. Paginação, sem jogar todas as fotos no browser.
- [ ] Testar Playwright em 390 px e 1440 px: dois tenants, fluxo completo, refresh no meio, erro de token expirado, teclado, contraste e foco, sem leak de objetos.
Aceite: secretário consegue revisar 10 itens, equipe executa fluxo de reparo, evidência e auditoria persistem após reload. Sem dependent UI de dados não autorizados.

### T08 — Operação, integração e piloto controlado (semanas 14–15; paralelo a T07 no CI e infraestrutura)

Arquivos compose.yaml, docs/protocols/{operations,incident,response,driver}.md, CI, api/tests/test_tenant_isolation.py e testes integrados.
- [ ] Ativar MFA, verificar AAL e membership, testar RLS, CSV formula injection, e autorização de todas as rotas. Cenários de URL expirada, chaves revogadas e segregação de buckets.
- [ ] Staging e produção com credenciais separadas; restore banco em ambiente isolado, teste de migração e permissões. Alertas de turno sem foto, fila com idade alta, quarantine age, falha de inferência, falta de espaço e vazamento.
- [ ] Teste ponta a ponta com dataset sintético e com dados de campo tratados/autorizados. Simular perda de conexão, memória/armazenamento, crash worker, upload duplicado, rollback de modelo e restore.
- [ ] Manual de uma página do motorista, kit com suporte/energia/posicionamento, teste de campo e formação da secretaria.
Aceite: nenhuma falha crítica/alta de segurança pendente, backup restaurado, contrato/ordem formal para piloto, kit aprovado pelo operador. Atender condição de quatro semanas de captura contínua antes de considerar operação estável.

### T09 — Operação piloto e próxima versão (semanas 16–27)

- [ ] Implantar 3–5 kits no município contratado. Registrar suporte e custo real; revisar semanalmente no primeiro mês.
- [ ] Entregar relatório mensal e evidências dos KPIs, tratamento de solicitações e melhoria de dataset com aprovação.
- [ ] Revisar se confirmou 70% ou mais dos candidatos enviados à equipe; medir tempo de reparo, uso efetivo, cobertura, custo total; buscar renovação ou outro cliente. Revisitar escopo após evidências.
Aceite de negócio: renovação ou segundo cliente e contribuição bruta positiva, com contrato e números registrados, sem usar estimativas como resultados reais.

## 8. Orquestração para agentes

Um integrador controla contrato, migrações e merges. Cada agente pode trabalhar em branch/worktree no disco E com escopo e commits definidos, evitar edição do mesmo arquivo e usar contrato estável. Não iniciar desenvolvimento de produto antes de liberar T01 pelo gate, conforme plano recebido.

| Agente | Tarefas | Pode iniciar em paralelo | Entrega após gate |
|---|---|---|---|
| A1 — Android/Campo | T02 e bancada de coleta | Especificar kit e matriz de ensaio enquanto gate 0; codificar após T01 | APK debug local, testes Kotlin, relatório aparelho e medidas |
| A2 — API/Dados | T01/T03/T06, schema e contratos | Definir OpenAPI e migrations proposta; marcar congelamento; integrar T03 com A1/A3 | OpenAPI final, migrations, API e regressões PostGIS |
| A3 — Visão computacional | T04 e calibração T05 | Planejar taxonomia, licenças e benchmark; integrar com T03 | Manifest, pesos externos aprovados, métricas e relatórios |
| A4 — Geodados/Fluxo | T05/T06 associação/prioridade | Especificar casos geográficos e cálculo enquanto A2 define schema | Módulos geo e prioridade, testes dedup/reparo |
| A5 — UI/UX | T07 | Wireframes e mocks pelo contrato; integrar após T06 | Painel responsivo, e2e e documentação |
| A6 — Segurança/QA/Infra | T08 e revisão desde T01 | Matriz de ameaça, casos de isolamento e infra staging | Testes adversariais, CI, relatório risco/restore e aceite |

Equipe pode agrupar papéis conforme capacidade; limite de slots é operacional. Prioridade de paralelismo após gate: A1/A2/A3 simultâneos, A4 com calibração antes da associação, A5 com mocks e A6 como revisor rotativo. Em revisão cruzada A2 revisa integração A1, A6 revisa A2/A3, A3 revisa A4, A4/A6 revisam A5; integrador recebe divergências e decide por evidência.

Formato obrigatório de devolução: tarefa, branch, commit, arquivos, contratos modificados, comandos e totais de teste, evidência sanitizada, limitações, alterações de segurança/performance, risco remanescente, próximo passo e resultado do review. Não fazer deploy remoto nem publicar dados/repo sem autorização para o destino.

## 9. Quality gates e indicadores

### Primeira revisão — tarefa isolada

Teste falha antes da correção e passa depois, regressões, formatos e validações corretos, código mínimo, observabilidade, integridade tenant, race/retry, sem leaks de dados/segredos, licenças verificadas, comportamento de erro previsível. Graphify e RTK conforme ambiente, Ponytail review no diff. Conservar mudanças existentes de outros agentes. Item parcial permanece aberto.

### Segunda revisão — integração

Executar captura simulada → API → raw → anonimização → detector → ocorrência → revisão → comprovação de reparo, com duas cidades e duas versões de modelo. Injetar duplicação, falha de storage, crash worker, lease vencido, revogação dispositivo, sessão expirada, evento concorrente, anonimização falha, GPS ambíguo e ausência de cobertura. Conferir que a UI não abre original e que export só contém dados autorizados. Exercitar métricas com ground truth e backup/restore antes de aceitação. Não confundir testes sintéticos com avaliação real.

| Medida | Meta proposta ou modo de medir |
|---|---|
| Captura | 95% dos instantes/distâncias elegíveis registrados em rota de ensaio; medir descarte por motivo |
| Confiabilidade | 0 perdas de itens confirmados no teste de retry/reboot, 0 duplicatas para mesmos IDs |
| Modelo buraco | ≥80% precision e ≥60% recall em rota nunca vista; recall de ponta a ponta reportado |
| Privacidade | 0 placas ou rostos legíveis em 500 imagens auditadas; quarantine max conforme política; nenhum acesso raw no painel |
| Geolocalização | mediana ≤5 m e P90 ≤12 m em amostra elegível; informar taxa de elegibilidade |
| Dedup | medir taxa falsa de união e separação contra revisão; nenhuma união cruzada entre municípios; casos ambíguos revisáveis |
| Operação | quatro semanas contínuas sem intervenção diária; ≥70% de ocorrências enviadas confirmadas; tempo de reparo e uso do painel |
| Performance | API de lista P95 ≤ 500 ms em staging com 10.000 ocorrências sintéticas e 10 usuários; relatar hardware |
| Segurança | zero falha crítica/alta pertinente aberta, testes de isolamento e restore aprovados |
| Negócio | R$/km, R$/veículo/mês e margem real positiva; renovação ou segundo comprador |

Os limiares adicionados nesta revisão são propostas de engenharia. Depois da primeira medida, ajustar explicitamente com relatório, sem alterar o teste congelado para favorecer modelo. Os critérios comerciais e regras de contratação continuam com revisão jurídica do cliente.

## 10. Capacidade e custos técnicos

A 5 veículos × 80 km/dia × 22 dias = 8.800 km/mês. Espaçamento 20 m = 50 fotos/km → 440.000 fotos mensais. A 400 KB/foto, 176 GB mensais gerados (unidades decimais). A 10 m dobra o volume para 352 GB e a 5 m chega a 704 GB. A 20 m, 1,6 GB/dia por veículo. Quarentena 24 h corresponde a cerca de 8 GB/dia útil em 5 veículos, enquanto formato tratado pode ser diferente. Medir tamanho antes e depois.

Para benchmark de custo usar planilha reproduzível: fotos/km, bytes por foto, taxas de retenção de descartáveis/evidência, GB-mês acumulados, requests GET/PUT/DELETE, custo tráfego e tiles, tempo GPU; incluir DB/API/worker, backup, SMS/email se houver, observabilidade, suporte e amortização do kit.

Se pipeline processa N imagens/s ponta a ponta, GPU-horas aproxima-se de 440.000 / (N × 3.600) + overhead. A 10 img/s são ~12,2 h sem overhead; a 1 img/s são ~122,2 h. São exemplos de aritmética, não benchmark. Fazer medição com blur e detecção completos e tempo de leitura, gravação e dimensionamento real, pois anonimização pode ser gargalo.

Custo mensal = banco + API/worker + GPU + storage + operações de objetos + egress/tiles + backup/observabilidade + suporte + reposição/amortização kit + rotulagem e licenças proporcionais.
Custo/km = custo incremental/total conforme relatório dividido por km válidos efetivamente cobertos; explicitar denominador e também reportar custo por km rodado.
Custo por ocorrência confirmada = custo operacional / total de ocorrências confirmadas, deduplicadas.
Receita, cobrança e amortização: seguir validação comercial, comparar com contratos de escopos equivalentes; a referência legal de dispensa em 2026 é R$ 65.492,11 (art. 75 II), dependente das hipóteses e critérios legais aplicáveis, e rever em ano da contratação. [Decreto 12.807/2025](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/decreto/d12807.htm).

A previsão de infraestrutura em reais aguarda cotação do provedor, kit e desempenho real de blur/inferência. Não prometer a hipótese de custo baixo enquanto suporte e volume não forem medidos.

## 11. Fontes verificadas e referências do plano base

- [Prefeitura de Curitiba — Zeladoria Digital](https://www.curitiba.pr.gov.br/noticias/greca-lanca-zeladoria-digital-sistema-de-deteccao-de-problemas-nas-ruas-de-curitiba/72772): confirma operação com sensor, câmera e veículos diversos; é referência técnica, escopo não idêntico.
- [Diário Oficial de Batatais de 16/05/2024](https://www.batatais.sp.gov.br/uploads/diarios/713/diario_202405161435572617930.pdf): registro Mapzer R$ 204.600,00 a conferir escopo/prazo; uma evidência inicial, não encerra pesquisa PNCP.
- [Android foreground start](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start), [CameraX](https://developer.android.com/media/camera/camerax/architecture), [WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work).
- [EgoBlur](https://github.com/facebookresearch/EgoBlur), [RF-DETR](https://github.com/roboflow/rf-detr), [RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector).
- [Supabase regiões](https://supabase.com/docs/guides/platform/regions), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [PostGIS ST_DWithin](https://www.postgis.net/docs/ST_DWithin.html).
- [LGPD](https://planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm), [ANPD incidentes](https://www.gov.br/anpd/pt-br/anpd/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis), [Decreto de limites 2026](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/decreto/d12807.htm).

Contexto fonte: texto enviado por Theo, intitulado “Lupa do Asfalto: plano, arquitetura e implementação”, @TechDigVue. As premissas do material foram preservadas e as decisões novas da revisão R1 indicadas no corpo. Antes de iniciar, agente integrador confirma projeto remoto, ambiente e o gate comercial, congela os contratos e mantém este documento como referência.
