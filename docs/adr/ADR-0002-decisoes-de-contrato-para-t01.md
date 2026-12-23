# ADR-0002 — Decisões de contrato antes do T01

- **Status:** ACEITA pelo integrador como base para corrigir as especificações do T00. O contrato só é congelado no T01.
- **Data:** 2026-12-22
- **Responsável:** integrador
- **Origem:** 21 divergências do [relatório de revisão cruzada](../reports/t00/revisao-cruzada-t00.md) e perguntas dos agentes A1 a A6

Este ADR não abre o T01 nem altera o Gate 0, que segue PENDENTE. Em conflito com um documento de `docs/protocols/t00/`, vale este ADR. Decisões marcadas **[Theo]** têm um padrão provisório e podem ser revertidas por ele sem retrabalho relevante antes do T01.

## 1. Vocabulário

| ID | Decisão |
| --- | --- |
| D-01 | `class_code` e o tipo da ocorrência usam a mesma lista: `buraco` e `descarte_irregular`. Outras classes de modelos externos são mapeadas no adaptador do detector e não entram no contrato. |
| D-02 **[Theo]** | Vocabulário de domínio em português (classes, ações, motivos, flags). Estados e códigos de erro em inglês. É o que o R1 já faz e muda o mínimo. |
| D-03 | Campo `position_method`, com `ground_plane_v0`, `capture_point` e `manual`. Entra na v1, em `detections` e `occurrences`. |
| Correlação | `request_id` é só a correlação de log e erro. A chave de idempotência do evento humano passa a se chamar `client_request_id`. Altera o R1 §3. |
| Evidência | Resposta do A2: `url` e `expires_at`. Sem largura e altura na v1. Payload de `verificar`: `evidence_photo_id`. |
| Ficha | Formato do A2: `{occurrence, observations, history}`. |

## 2. Fluxo de ocorrências

| ID | Decisão |
| --- | --- |
| D-04 | Fator desconhecido vale 0,5 e é sinalizado. Arredondamento de meio para cima, em decimal. `priority_factors` guarda, por fator, `{value, known}`, mais `reference_at`. |
| D-05 | Reincidência: `min(n, 3) / 3`, com `n` = turnos distintos com detecção vinculada. Idade desde `first_seen_at` ou da última reabertura, congelada no reporte de reparo. Gravidade em três níveis (0; 0,5; 1), informada em `confirmar`; antes disso, desconhecida. |
| D-06 | Três ações novas: `rejeitar` (de `candidate` para `rejected`), `iniciar_atendimento` (de `assigned` para `in_progress`) e `pedir_retorno` (de `repair_reported` para `in_progress`). Total de 11 ações. |
| D-07 | Foto posterior sem detecção é ligada por tabela própria, `occurrence_photo_links (tenant_id, occurrence_id, photo_id, link_type, linked_at)`, com `link_type = verificacao`. `occurrence_observations` continua exigindo detecção. |
| D-08 | Pendências ficam em `review_items`, com motivo, detecção e estado, e em `review_candidates`, com FK composta para as ocorrências candidatas. Pendência não cria ocorrência nem ordem de serviço. |
| D-09 | Instantes de reparo, verificação e reabertura derivam de `occurrence_events`. Sem colunas novas. |
| Vínculo | `link_type` de `occurrence_observations`: `observacao`, `historica`, `reabertura`. `UNIQUE (tenant_id, detection_id)`: unir e separar movem o vínculo, e o histórico fica nos eventos. |
| Mesma foto | No máximo uma detecção por foto e execução pode ser associada automaticamente a uma mesma ocorrência. A segunda vai a revisão. |
| Rejeitadas | Detecção nova dentro do raio de ocorrência `rejected` vai a revisão, para não recriar o mesmo falso positivo a cada passagem. |
| D-21 **[Theo]** | Evidência de reparo na v1 vem só de nova passagem de dispositivo. `reportar_reparo` aceita texto. Upload pela equipe fica para depois, pela mesma quarentena e anonimização. |

## 3. Captura e localização

| ID | Decisão |
| --- | --- |
| D-11 | `ShiftCloseRequest` recebe `discard_counts`, com lista fechada: `fix_invalido`, `fix_velho`, `precisao_baixa`, `velocidade_baixa`, `qualidade_imagem`, `sem_espaco`, `camera_indisponivel`. Distância ainda não percorrida não é descarte e não é contada. Cobertura na v1 deriva dos pontos das fotos; tabela de segmentos fica fora. |
| D-12 | Metadados opcionais novos na foto: `fix_age_ms` (calculado no aparelho com relógio monotônico), `heading_accuracy_deg` e `heading_source` (`gnss`, `bussola`). `app_version` vai no turno. Heading ausente é nulo, nunca 0. |
| D-19 | O gate é `distância >= 20 m`, sem tolerância. A tolerância existe só nos testes, que usam pontos afastados da fronteira o bastante para não depender da fórmula. Os testes de associação são parametrizados por `r ± 0,1 m`. |
| D-20 | Mantém o fix de até 2 s do R1. A posição da câmera é avançada por `speed_mps × idade do fix` ao longo do heading antes da projeção. Sem heading válido, esse valor soma na incerteza. Associação automática só com incerteza de até 8 m. O raio de 8 m é parâmetro, e o valor final sai da bancada do T05. |
| 401 | Ver D-13. |

## 4. API, erros e rotas

| ID | Decisão |
| --- | --- |
| D-10 | Evidência de foto do próprio município ainda sem anonimização aprovada: 409, com `privacy_pending` ou `privacy_failed`. Foto inexistente, de outro município ou fora do escopo do papel: 404. |
| D-13 | 401 com código: `token_expired` (renovar em `/v1/device/token`), `device_revoked` e `credential_invalid` (novo cadastro). |
| D-14 | 404 para objeto inexistente, de outro município ou fora do escopo do usuário. 403 para ação que o papel nunca pode executar (`role_forbidden`), usuário sem vínculo ativo (`no_membership`) e tipo errado de credencial (`wrong_principal`). |
| `tenant_id` | No corpo ou na query: 422. Em cabeçalho: nunca lido. |
| D-17 | Exportação CSV: colunas de texto que comecem com `=`, `+`, `-`, `@`, tabulação ou retorno de carro recebem apóstrofo na frente. Colunas numéricas são escritas como número finito, sem apóstrofo, para preservar coordenadas negativas. |
| D-18 | A v1 passa de 15 para 22 rotas. Novas: `GET /v1/me`, `GET /v1/departments`, `GET /v1/devices`, `POST /v1/devices/enrollment-codes`, `POST /v1/devices/{id}/revoke`, `GET /v1/reviews`, `POST /v1/reviews/{id}/resolve`. As de dispositivo exigem `municipal_admin`. |
| Privacidade | `privacy_state` (`pending`, `approved`, `failed`) e versão da política entram em `photos` e em `PhotoStatus`. `redacted_key` só existe com `approved`. |
| Motorista | `/v1/coverage` não expõe velocidade nem identificação de motorista. |

## 5. Isolamento e banco

**D-16. Como o RLS é aplicado.**

1. `ENABLE` e `FORCE ROW LEVEL SECURITY` em toda tabela de domínio, com política por `app.tenant_id`, definida com `SET LOCAL` em cada transação. Sem contexto, nenhuma linha.
2. **Fila.** `claim_job` é `SECURITY DEFINER` de um papel dedicado, `lupa_queue`, `NOLOGIN`, sem `BYPASSRLS`. Só esse papel tem política que enxerga `jobs` de todos os municípios, e só tem `SELECT` e `UPDATE` das colunas de lease. A função devolve município, tarefa e token; o worker define o contexto e trabalha sob a política normal.
3. **Resolução de identidade.** Funções `SECURITY DEFINER` de outro papel dedicado, `lupa_resolver`, com política de leitura só em `devices`, `memberships` e nos códigos de cadastro. Elas recebem credencial já validada ou o hash dela e devolvem no máximo uma linha. O consumo do código de cadastro é uma única operação atômica.
4. Toda função `SECURITY DEFINER` fixa `search_path` e tem `EXECUTE` revogado de `PUBLIC`.
5. **Um vínculo ativo por usuário no MVP:** índice único em `memberships (user_id) WHERE active`. Quem atua em dois municípios precisa de duas contas até haver regra de seleção.
6. Privilégios documentados em matriz por tabela, coluna e papel. O detector pode atualizar `photos.processing_state` e `photos.error_code`, e ler e atualizar `occurrences` na associação.

| ID | Decisão |
| --- | --- |
| D-15 | Catálogo único de testes de isolamento, do A6, com prefixos `ISO-DB`, `ISO-API` e `ISO-STO`. O A2 remove os seus `ISO-01` a `ISO-13` e referencia o catálogo. Nenhum caso do A2 pode se perder na fusão. |
| Banco **[Theo]** | O schema não depende de função exclusiva do Supabase. O T01 usa PostgreSQL com PostGIS local. A hospedagem fica em aberto. |
| Migrations | O T01 congela 0001 a 0005. De 0006 em diante seguem como proposta até T03 a T06. |
| Workers | Sanitizador e detector são dois processos, com credenciais distintas. Só o sanitizador lê o original. Nenhum dos dois tem rede de saída além de banco e storage. Altera o R1 §2, que previa um processo. |
| Quarentena | O original é apagado em até 24 h sempre, mesmo que a anonimização falhe. Foto não anonimizada no prazo vai a `failed` com `raw_expired`. Alerta operacional em 12 h. Ninguém vê o original para revisar falha. Proposta a confirmar com o controlador. |

## 6. Consequências

- Mais sete rotas, três tabelas de fluxo e uma de códigos de cadastro. É o mínimo para que a revisão humana, a verificação de reparo e o cadastro de dispositivo descritos no R1 funcionem.
- Se fotos ficarem presas por mais de 24 h, a evidência se perde. É uma escolha a favor da privacidade.
- O R1 não é editado. Este ADR registra os pontos em que ele muda: `client_request_id`, dois processos de worker, 22 rotas e 11 ações.
- Continuam abertas e dependem do Theo: licença do detector, hospedagem do banco, evidência enviada pela equipe, orçamento de GPU e autorização do T01.

## 7. Correções depois da crítica dos agentes

Registradas em 2026-12-22. Prevalecem sobre as seções 1 a 5. Os defeitos E-01 a E-03 foram reproduzidos pelo A6 em PostgreSQL 16 descartável; os demais vêm de análise de texto.

| ID | Defeito encontrado | Correção |
| --- | --- | --- |
| E-01 | `lupa_resolver` só tinha leitura, então o consumo do código de cadastro atingiria zero linhas, sem erro. | O papel recebe política e privilégio de `UPDATE` só na coluna `used_at` dos códigos de cadastro. A função usa `UPDATE ... RETURNING` e falha se não houver linha. A API cria o dispositivo na mesma transação, já com o município definido. |
| E-02 | Dentro da função, o papel corrente é o dono dela, não o worker. O filtro por papel não funcionaria. | Funções separadas por tipo: `claim_sanitize_job` e `claim_detect_job`, e as de conclusão correspondentes, que conferem o `lease_token`. Cada worker só tem `EXECUTE` nas suas. Nenhum worker escreve direto em `jobs`. |
| E-03 | Membro de `lupa_queue` herdaria a visão de toda a fila. | Nenhum papel é membro de `lupa_queue` nem de `lupa_resolver`. Vira teste. |
| E-04 | A exclusão em 24 h dependia do worker, que pode estar parado. | Processo agendado próprio, com papel `lupa_janitor`: apaga o original vencido, sem poder lê-lo, e emite o alerta de 12 h. Regra de expiração do bucket como segunda camada, se o provedor oferecer. |
| E-05 | Não estava dito se a revogação vale na hora. | A API confere `revoked_at` a cada requisição. No aparelho revogado, captura e envio param, e as fotos retidas são apagadas no prazo do spool. Prazo proposto: 7 dias, a confirmar. |
| E-06 | O detector atualizaria qualquer coluna de `occurrences`. | Só `estimate_point`, `uncertainty_m`, `position_method`, `last_seen_at`, `version` e as colunas de prioridade. Nunca estado, secretaria ou responsável. Recebe também `INSERT` em `review_items`, `review_candidates` e `occurrence_photo_links`, e leitura de `occurrence_events`. |
| E-07 | "Sempre em 24 h" conflita com preservação legal. | O padrão continua 24 h. Suspensão só por ordem escrita do controlador, por foto e auditada. Não há função para isso na v1. |
| E-08 | 409 indefinido para foto sem vínculo com ocorrência. | 404. |
| E-09 | Faltava motivo de descarte para ausência de fix e unidade de contagem. | Motivo novo: `sem_fix`. Os contadores contam avaliações do gate, uma por segundo no máximo, não eventos de GPS. |
| E-10 | Instante de medição de `fix_age_ms` indefinido. | É medido na exposição da imagem. Acima de 2 s, a foto é descartada como `fix_velho`. |
| E-11 | O gate aceita precisão de até 15 m, mas a associação automática exige até 8 m. | Mantido de propósito: fotos entre 8 e 15 m são aceitas e vão a revisão. A proporção é medida no T02; se for alta, o limite muda. |
| E-12 | Candidato a verificação não entrava na fila de revisão. | `review_items.kind`: `associacao`, `reabertura`, `verificacao`. `detection_id` passa a ser opcional e `photo_id`, obrigatório. |
| E-13 | `occurrence_photo_links` não registrava a execução. | Recebe `run_id` e `model_version_id`. |
| E-14 | "A segunda detecção" era ambíguo. | A mais próxima é associada; as demais vão a revisão. Duas caixas da mesma foto sem ocorrência prévia criam duas ocorrências. |
| E-15 | Ocorrência rejeitada geraria pendência a cada passagem. | Uma pendência aberta por ocorrência e tipo. Passagens novas só atualizam a existente. Vale apenas para a mesma classe. |
| E-16 | O avanço da posição ignorava o erro de heading. | O termo `avanço × erro de heading` entra na incerteza. Sem velocidade ou sem idade do fix, não há associação automática. |
| E-17 | Faltavam transições. | `rejeitar` vale também em `confirmed` e `reopened`. `atribuir` leva `reopened` a `assigned`. Depois de `pedir_retorno`, a idade volta a contar desde `first_seen_at`. Foto anterior ao fechamento que chega depois entra como `historica`. |
| E-18 | Raio de busca com incerteza nula. | Busca fixa de 20 m, só para revisão. |
| E-19 | A bancada de anonimização precisa de originais que a produção apaga. | Conjunto próprio, de coleta autorizada à parte, em armazenamento separado da produção e com termo próprio. Nunca sai da quarentena de produção. |

**Riscos aceitos na especificação e ainda não tratados**

- A política por variável de sessão não protege contra injeção de SQL nem contra worker comprometido. Consultas parametrizadas são obrigatórias, e o risco residual fica na matriz do A6 como crítico.
- Atrasar a fila por mais de 24 h destrói evidência de todos os municípios.
- O índice de um vínculo por usuário impede dois papéis para a mesma pessoa. A mensagem de erro é genérica, para não revelar vínculo em outro município.

## 8. Fechamento da segunda crítica

Última rodada do T00. O que aparecer depois vira pendência do T01, para ser resolvido com código e teste, não com mais texto.

| ID | Problema | Decisão |
| --- | --- | --- |
| F-01 | Resolver poderia reabrir código usado. | A política exige `used_at` nulo antes e preenchido depois. |
| F-02 | `lupa_queue` só altera colunas de lease. | Pode também alterar `state`, `attempts`, `next_run_at` e `error_code`. A conclusão do `sanitize` cria o job `detect` na mesma transação. `delete_raw` e `reconcile` são do `lupa_janitor`. |
| F-03 | No PostgreSQL 16, quem cria um papel sem ser superusuário vira membro dele com `ADMIN`. | Exceção escrita: só `lupa_migrator` pode constar como membro, sem herdar (`INHERIT FALSE, SET FALSE`). O teste aceita só esse caso. |
| F-04 | O detector não podia atualizar a pendência aberta. | Recebe `UPDATE` só em `review_items.last_seen_at` e `detection_count`. |
| F-05 | Faltava a chave de unicidade da pendência, e uma detecção nova poderia sumir dentro dela. | `review_items` recebe `occurrence_id` opcional. Índice único parcial por município, ocorrência e tipo, com pendência aberta. Com várias candidatas, `occurrence_id` é nulo e não há unificação. Cada detecção adicional fica em `review_item_detections`. |
| F-06 | O detector poderia sobrescrever ponto corrigido por pessoa. | Com `position_method = manual`, `estimate_point` e `uncertainty_m` não são alterados por processo automático. O detector lê de `occurrence_events` só tipo, versão e data. |
| F-07 | Estado `failed` da foto era ambíguo. | `failed` é terminal e sempre traz `error_code`. Na v1: `raw_expired`, `sanitize_error`, `detect_error`. |
| F-08 | `lupa_janitor` vigiava a si mesmo. | O alerta sai de um monitor externo, que cobra um sinal de vida do janitor. |
| F-09 | Baixa qualidade sem candidata. | Nova ocorrência em `candidate`, com flag. |
| F-10 | Idade de ocorrência reaberta que recebe `pedir_retorno`. | Conta desde a última reabertura; sem reabertura, desde `first_seen_at`. |
| F-11 | Tipo da pendência de reparo contestado. | `verificacao`. |
| F-12 | `sem_fix` contra `fix_velho`. | `sem_fix`: nenhum fix válido desde o início do turno. `fix_velho`: há fix, com mais de 2 s. |

**Pendências que passam ao T01 ou depois**

- Conjunto de originais para a bancada de anonimização: prazo, acesso, criptografia e descarte. Bloqueia a coleta, não o T01.
- Ordem de preservação legal não tem função na v1 e, portanto, não pode ser cumprida. Tem de ser resolvida antes de qualquer piloto.
- Início da contagem dos 7 dias do spool e aparelho revogado sem rede (T02).
- Captura em curva, via e sentido, janela temporal, deslocamento de entulho e método do P90 (T05).

## 9. Resultado do ensaio de banco

O A2 executou o desenho da seção 5 em PostgreSQL 16.16 com PostGIS 3.4, em banco descartável com 14 tabelas mínimas: 92 verificações passaram. É prova do desenho, não do produto; schema completo e migrations não foram executados.

- **F-02, correção:** `lupa_queue` recebe também `INSERT` em `jobs`, restrito por política a `job_type = 'detect'`. Sem isso a conclusão do `sanitize` falha.
- **Teste do janitor:** o janitor precisa enxergar a foto cujo original já apagou, para registrar a exclusão. O caso correspondente do catálogo do A6 passa a exigir que ele não leia o objeto, e não que a linha fique invisível.
- **Backup:** `pg_dump` pelo dono falha com `FORCE RLS`. O papel de backup, com `BYPASSRLS` e credencial própria, é exceção a definir no T01.
- **Aceitos:** `severity` obrigatório em `confirmar`; `expected_detection_count` em `resolve`; prazo gravado de 23 h, com margem para cumprir 24 h; sem horário por ponto e sem dispositivo em `/v1/coverage`.
- **Pendências do T01:** as listadas no §9 do documento de schema do A2.

## 10. Precedência e fronteira do congelamento

Resultado da reanálise cruzada final. **Em conflito entre seções, vale a de número maior.**

| ID | Decisão |
| --- | --- |
| G-01 | Papel `lupa_provision`, usado só por comando administrativo, nunca pela API: grava `municipalities`, `departments`, `memberships` e `camera_profiles`, sempre com o município definido na transação. Sem ele, nenhum papel conseguia criar um município. |
| G-02 | Perfil de câmera: `code` é único por município e já identifica a versão (`front-fixed-v1`). Nova calibração recebe novo `code`. A coluna `version` sai. |
| G-03 | Rotas congeladas no T01: cadastro e token de dispositivo, gestão de dispositivos, turnos, envio e status de foto, `/v1/me`, `/v1/departments`, `/healthz` e `/readyz`. Ocorrências, evidência, revisões, lista do dia, cobertura e exportação seguem provisórias até T05 a T08. |
| G-04 | Os testes de contrato que dependem das migrations 0006 a 0008 (CT-08, CT-13 e CT-20) pertencem a T03 e T06, não ao T01. |
| G-05 | Usuário sem segundo fator recebe 403 com `mfa_required`. |
| G-06 | Pendência com várias detecções é decidida por detecção, não em bloco, para não unir buracos distintos. Detalhar no T05. |
| G-07 | Na v1, `atribuir` aponta para a secretaria. Responsável individual fica fora até existir rota que liste pessoas. |

## 11. Decisões tomadas na implementação do T01

| ID | Decisão |
| --- | --- |
| H-01 | Papéis, extensão PostGIS e logins são criados por `lupa.bootstrap`, com administrador, uma vez por banco. Saem da migration 0001: papéis são globais no servidor e a extensão exige superusuário, que `lupa_migrator` não é. |
| H-02 | A autorização usa uma transação curta e devolve a conexão antes de a rota começar; a rota abre a sua. Com uma transação só, 80 acessos simultâneos travavam a API de todos os municípios. Uma revogação entre as duas vale na requisição seguinte. |
| H-03 | Privilégios e políticas ficam em `api/tests/access_matrix.txt`, gerado do banco. Qualquer mudança aparece no diff da revisão. Vale sobre a matriz do documento do A2. |
| H-04 | Foto em `failed` não volta: política restritiva impede sanitizador e detector de alterá-la. |
| H-05 | O storage privado passa do T01 para o T03, onde é usado pela primeira vez. O R1 pedia storage local no T01. O caso ISO-STO-04 vai junto. |
| H-06 | JSON ilegível responde 422 antes de conferir a credencial, porque o framework lê o corpo primeiro. Não revela nada sobre objetos. |
| H-07 | `route_id` não foi criado, por não haver tabela de rotas. |
| H-08 | Tolerância de relógio de 10 s nos tokens. Token de aparelho vale 15 min por padrão, configurável até 1 h; o valor final sai do T02. |
