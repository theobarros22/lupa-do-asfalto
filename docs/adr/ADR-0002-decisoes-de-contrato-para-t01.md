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
