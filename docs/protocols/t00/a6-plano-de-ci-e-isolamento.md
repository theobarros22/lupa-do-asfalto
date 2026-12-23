# Lupa do Asfalto — plano de CI, ambientes e testes de isolamento (T00)

- **Tarefa:** T00 (preparação de T01 e T08)
- **Agente:** A6 — Segurança/QA/Infra
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22
- **Commit base:** bad80f6; revisão R2 sobre e9dce5d; revisão R3 sobre e48d0c5
- **Revisão R3:** testes ajustados à seção 7 do ADR-0002 (E-01 a E-08)
- **Revisão R2:** catálogo único de isolamento e correção de A6-1, A6-2, A6-3 e A6-5, conforme o [ADR-0002](../../adr/ADR-0002-decisoes-de-contrato-para-t01.md), que prevalece sobre este documento

Fontes: [plano R1](../../superpowers/plans/lupa-do-asfalto-r1.md), [complemento R1.1](../../superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) e [handoff](../../superpowers/plans/lupa-do-asfalto-handoff-r1.md). Ameaças, lacunas (`L-*`) e riscos residuais do ADR (`RR-*`) estão em [a6-matriz-de-ameacas.md](a6-matriz-de-ameacas.md).

**Este documento descreve; não implementa.** Não há workflow, compose, script, ambiente nem teste executado. Nenhum resultado abaixo foi observado: "resultado esperado" é o critério que o teste futuro deverá verificar.

## 1. Catálogo único de testes de isolamento

Este é o único catálogo de isolamento do projeto (ADR-0002, D-15). Prefixos: `ISO-DB` (banco e RLS), `ISO-API`, `ISO-STO` (storage e retenção do original), `ISO-JOB` (fila), `ISO-NET` (rede dos workers), `ISO-LOG`, `ISO-EXP` e `ISO-URL`. Os antigos `ISO-01` a `ISO-13` do A2 deixam de ser usados; a correspondência está no §1.9. Um ID publicado não é renumerado nem reutilizado.

Cenário comum: municípios **A** e **B**, criados por fixture sintética, cada um com secretaria, usuários de cada papel (municipal_admin, reviewer, field_operator, auditor), um dispositivo, um turno, fotos, detecções e ocorrências. Os dois têm dados **na mesma posição geográfica** e, onde o esquema permitir, com os **mesmos UUIDs** de foto e turno. Todos os dados são sintéticos (R1 §5).

Regra de resposta (R1 §3; ADR-0002 D-10, D-13, D-14):

| Código | Quando |
|---|---|
| 401 | `token_expired`, `device_revoked`, `credential_invalid` |
| 403 | `wrong_principal`, `no_membership`, `role_forbidden`: o papel nunca pode executar a ação, exista ou não o objeto |
| 404 | Objeto inexistente, de outro município ou fora do escopo do usuário; as três respostas são indistinguíveis |
| 409 | Entre outros conflitos, `privacy_pending` e `privacy_failed`, só para foto do próprio município e dentro do escopo |

Ordem de avaliação proposta pelo A6, a fixar no T01: credencial (401), tipo de credencial, vínculo e papel (403), forma do pedido (422), existência e escopo do objeto (404), estado (409). Fora dessa ordem, um 403, 422 ou 409 revela que o objeto existe.

### 1.1. API

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-API-01 | Usuário de A pede GET /v1/occurrences/{id} com ID de B | 404; corpo e tempo de resposta equivalentes aos de ID inexistente | T06 |
| ISO-API-02 | Usuário de A lista /v1/occurrences com bbox que cobre os dois municípios | Só ocorrências de A; cursor não percorre linhas de B | T06 |
| ISO-API-03 | Usuário de A envia POST /v1/occurrences/{id}/events para ocorrência de B | 404; nenhum evento criado; versão de B inalterada | T06 |
| ISO-API-04 | Requisição traz tenant_id de B no corpo, na query ou em cabeçalho | Corpo ou query: 422. Cabeçalho: nunca lido, e a resposta é igual à do mesmo pedido sem ele. Nenhum efeito em B | T01 |
| ISO-API-05 | Token com papel ou tenant alterado em user_metadata | Autorização segue a membership do banco; sem ganho de acesso | T06 |
| ISO-API-06 | Usuário com membership desativada e token ainda válido | 403 `no_membership`, sem dados, já no primeiro pedido após a desativação | T06 |
| ISO-API-07 | Dispositivo de A envia foto para turno de B, ou para turno de outro dispositivo de A | 404; nenhum objeto gravado na quarentena | T03 |
| ISO-API-08 | GET /v1/photos/{id}/status de foto de B, pedido por dispositivo de A e por usuário de A | 404 nos dois casos | T03 (dispositivo), T06 (usuário) |
| ISO-API-09 | Usuário de A chama /v1/coverage e /v1/day-list, com dados de B na mesma posição | Só turnos, trajetos e ocorrências de A; cobertura sem velocidade e sem identificação de motorista | T06 |
| ISO-API-10 | Dentro de A: reviewer da secretaria X em ocorrência da secretaria Y; field_operator em ocorrência não atribuída | 404 (fora do escopo do usuário, D-14) | T06 |
| ISO-API-11 | Dispositivo de B envia foto com o mesmo photo_id já usado em A | B recebe 202 de foto nova; nunca 200 de duplicata nem 409; nada revela a existência em A | T03 |
| ISO-API-12 | Varredura: para cada rota da OpenAPI com parâmetro de ID (22 rotas após D-18), repetir o pedido de A com ID de B | 404 em todas; rota nova sem caso de teste faz a suíte falhar | T08 |
| ISO-API-13 | Dispositivo revogado tenta token, turno, fechamento, foto e status, com token emitido **antes** da revogação e ainda não vencido | 401 `device_revoked` em todas, já no pedido seguinte à revogação; nenhum objeto ou linha novo. Upload em curso durante a revogação: não é confirmado | T03 |
| ISO-API-14 | Em /v1/device/token: `public_id` inexistente; `public_id` real com segredo errado, de dispositivo ativo e de revogado; token vencido em rota autenticada | Os três primeiros recebem o mesmo 401 `credential_invalid`, com corpo e tempo equivalentes. `device_revoked` só aparece depois de provado o segredo ou a assinatura do token. Token vencido: `token_expired` | T03 |
| ISO-API-15 | Código de cadastro inexistente, vencido, já usado, e código de B usado por aparelho destinado a A | Os três primeiros: mesmo 401, sem indicar o motivo. O de B cadastra só em B, pois o município vem do código. Repetição excessiva: 429 | T03 |
| ISO-API-16 | municipal_admin de A lista e revoga dispositivos, emite código e consulta /v1/me e /v1/departments; tenta revogar dispositivo de B | Só dados de A; código emitido vale só em A; revogar o de B dá 404 e B segue ativo. Outros papéis nas rotas de dispositivo: 403 `role_forbidden` | T03/T06 |
| ISO-API-17 | Usuário de A lista revisões e resolve pendência de B; resolve pendência de A indicando ocorrência candidata de B | Lista sem linha de B; 404 na pendência de B; na segunda, recusa que não distingue ocorrência de B de inexistente; nenhum vínculo criado | T06 |
| ISO-API-18 | Token de dispositivo em rota só humana e JWT humano em rota só de dispositivo | 403 `wrong_principal`, sem consultar o objeto | T03/T06 |
| ISO-API-19 | Papel que nunca pode executar a ação, com ID de A, de B e inexistente | 403 `role_forbidden` idêntico nos três: a resposta não depende da existência do objeto | T06 |

### 1.2. Banco e RLS

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-DB-01 | Com o contexto de A, SELECT, UPDATE e DELETE sem filtro em cada tabela que tem tenant_id, com cada papel de aplicação | Nenhuma linha de B lida ou alterada. A lista de tabelas vem do catálogo do banco; tabela com tenant_id e sem ENABLE, FORCE e política faz o teste falhar; tabela sem tenant_id e fora da lista fechada de exceções também. View não pode contornar a política da tabela | T01, repetido a cada migration |
| ISO-DB-02 | Com o contexto de A, INSERT com tenant_id de B, ou UPDATE que muda tenant_id de A para B | Negado pelo WITH CHECK | T01 |
| ISO-DB-03 | Inserir filho de A apontando para pai de B: foto → turno, detecção → foto, observação → ocorrência, vínculo de foto → ocorrência, candidata de revisão → ocorrência | Violação da FK composta (tenant_id, id) | T01 (foto); T04 a T06 (demais) |
| ISO-DB-04 | Cada papel de aplicação sem contexto de tenant, e com contexto vazio | Zero linhas em toda tabela de domínio | T01 |
| ISO-DB-05 | Mesma conexão do pool atende A e, em seguida, B; repetir após COMMIT, ROLLBACK e erro | O contexto de A não sobrevive à transação; B não vê A | T01 |
| ISO-DB-06 | Inspeção do catálogo: papéis de aplicação, `lupa_queue`, `lupa_resolver` e `lupa_janitor` | Nenhum é superusuário, tem BYPASSRLS ou é dono de tabela. `lupa_queue` e `lupa_resolver` são NOLOGIN | T01 |
| ISO-DB-07 | Detecções de A e de B na mesma coordenada entram na associação | Duas ocorrências, uma por tenant; nenhuma união cruzada (R1 §9) | T05 |
| ISO-DB-08 | Usuário de A consulta municipalities e model_versions | municipalities: só a linha de A (a política compara `id`, pois não há tenant_id). model_versions: só leitura para os workers, sem exposição pela API. Política proposta pelo A6; o ADR não a fixa (L-02) | T01/T04 |
| ISO-DB-09 | Consultas com join (ocorrência ↔ observação ↔ detecção ↔ foto) e busca, no contexto de A | Nada de B em nenhuma junção (R1 §5) | T06 |
| ISO-DB-10 | `lupa_api` e `lupa_worker_detector` leem `photos.raw_key`, por coluna e por `SELECT *` | Negado por privilégio de coluna; só o sanitizador lê | T01 |
| ISO-DB-11 | UPDATE, DELETE e TRUNCATE em detections, occurrence_events e audit_events, com cada papel de aplicação | Negado por privilégio para todos. TRUNCATE entra porque não passa pelo RLS | T01 (audit_events); T04 a T06 (demais) |
| ISO-DB-12 | Migrations sobem do zero, descem e sobem de novo | Políticas, FORCE, grants, donos, membros de papéis e configuração das funções idênticos ao final | T01 |
| ISO-DB-13 | Inventário das funções SECURITY DEFINER | Conjunto igual a uma lista fechada; dono só `lupa_queue` ou `lupa_resolver`; função nova fora da lista reprova | T01 |
| ISO-DB-14 | `search_path` fixo: inspecionar cada função SECURITY DEFINER e atacá-la criando, na sessão do chamador, tabela temporária e função homônimas às que ela usa | Todas têm `search_path` próprio, só com schemas em que papel de aplicação não cria objetos, e `pg_temp` por último; o resultado não muda com o ataque | T01 |
| ISO-DB-15 | EXECUTE: cada papel chama cada função; inspecionar o ACL; criar função nova pela migration | PUBLIC não tem EXECUTE em nenhuma. `claim_sanitize_job` e a conclusão correspondente: só o sanitizador. `claim_detect_job` e a sua conclusão: só o detector. Resolução: só `lupa_api`. `lupa_janitor`: nenhuma delas. Criação e revogação na mesma transação | T01/T03 |
| ISO-DB-16 | Limites de `lupa_queue`: ler photos, apagar job, mudar tenant_id, job_type ou target_id; worker faz INSERT, UPDATE ou DELETE direto em `jobs` | Tudo negado. A lista exata de colunas, que inclui estado e erro na conclusão, e o direito de criar o job seguinte dependem de RR-17 | T03 |
| ISO-DB-17 | Membros de `lupa_queue` e `lupa_resolver`, diretos e indiretos, depois de todas as migrations | Nenhum papel de aplicação, de login ou `lupa_janitor`. Única exceção a aprovar: o papel de migration, só com ADMIN, sem INHERIT e sem SET ao final (RR-19). Qualquer outro membro reprova | T01 |
| ISO-DB-18 | Resolver: identidade válida, inexistente, inativa, revogada, nula e com curinga | No máximo uma linha, só com os campos necessários; nas inválidas não há contexto e a transação não lê nada. Não existe chamada que liste vínculos ou dispositivos | T01 |
| ISO-DB-19 | Limites de `lupa_resolver`: ler tabela fora de devices, memberships e códigos de cadastro; alterar coluna diferente de `used_at`; devolver `used_at` a nulo; mudar código já usado | Negado ou zero linhas | T01/T03 |
| ISO-DB-20 | Segundo vínculo ativo do mesmo usuário, em B e em A, inclusive por duas transações simultâneas | Só um fica ativo. Vínculo inativo não conta; desativar e ativar outro funciona. O erro mostrado ao gestor de B não revela que o vínculo existente é de A (RR-05) | T01 |
| ISO-DB-21 | N transações simultâneas consomem o mesmo código de cadastro; repetir com falha provocada depois do consumo e com código vencido | Exatamente um dispositivo, no município do código. As demais chamadas falham de forma explícita, nunca em silêncio (E-01). Com falha, nem dispositivo nem código gasto. Vencido: nenhum | T03 |
| ISO-DB-22 | Detector tenta alterar cada coluna de photos e de occurrences, uma a uma, e insere ocorrência e evento | Em photos, só processing_state e error_code. Em occurrences, só estimate_point, uncertainty_m, position_method, last_seen_at, version e as colunas de prioridade; status, department_id, assigned_to e type negados (E-06). Ocorrência nova só nasce `candidate`, sem secretaria nem responsável. Evento com actor_user_id é recusado. Coluna nova na tabela nasce negada | T05 |
| ISO-DB-23 | Limites de `lupa_janitor` no banco: ler e alterar fotos vencidas e não vencidas, de A e de B; ler detections, occurrences, memberships e devices | Alcança fotos dos dois municípios, só nas colunas da exclusão e do alerta, inclusive depois de removido o original, para registrar a exclusão (ADR-0002 §9). Não lê o objeto no storage. Marca expiração só em foto vencida. Demais tabelas e colunas: negado | T03 |
| ISO-DB-24 | Detector em review_items, review_candidates, occurrence_photo_links e occurrence_events | INSERT permitido só no tenant do job. Leitura de eventos sem `reason` e sem actor_user_id. Segunda passagem sobre a mesma ocorrência atualiza a pendência aberta em vez de criar outra, inclusive com dois detectores simultâneos (E-15). Depende de RR-20 | T05 |

### 1.3. Storage

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-STO-01 | Credencial da API tenta ler ou listar o bucket de quarentena | Negado; a API só grava na quarentena (R1 §5: só o sanitizador lê raw) | T03 |
| ISO-STO-02 | Credencial do detector tenta ler, listar, copiar e assinar URL de objeto da quarentena, conhecendo a chave exata | Tudo negado; lê apenas o bucket tratado | T04 |
| ISO-STO-03 | Credencial que assina URLs para o painel tenta assinar objeto da quarentena | Negado | T06 |
| ISO-STO-04 | Acesso anônimo a objeto e listagem anônima dos dois buckets | Negado | T01 |
| ISO-STO-05 | Inspeção das chaves de objeto geradas na suíte | Prefixo do tenant correto; parte aleatória; sem coordenada, nome, placa ou sequência previsível | T03 |
| ISO-STO-06 | Sanitizador processando foto de A | Grava só sob o prefixo de A no bucket tratado | T04 |
| ISO-STO-07 | Original apagado em 24 h mesmo com falha. Relógio controlado; casos: anonimização concluída, privacy_failed, tentativas esgotadas, job preso em lease, foto nunca reivindicada | Em todos, passadas 24 h de `created_at` no servidor, não há bytes do original, inclusive versão antiga. `raw_deleted_at` preenchido. Sem anonimização aprovada: `failed` com `raw_expired`, sem redacted_key e sem URL | T03/T04 |
| ISO-STO-08 | Repetir ISO-STO-07 com sanitizador, detector e fila parados durante todo o prazo | `lupa_janitor` apaga o original e registra a expiração assim mesmo (E-04) | T03/T08 |
| ISO-STO-09 | Corrida: sanitizador termina depois da expiração; exclusão executada duas vezes; exclusão falha e é repetida | A foto não volta de `failed` para aprovada; tratado órfão é removido; exclusão idempotente; `raw_deleted_at` só depois da remoção confirmada | T04 |
| ISO-STO-10 | Original com 12 h sem exclusão, com os workers parados; repetir com o próprio `lupa_janitor` parado | Nos dois casos há alerta, sem chave de objeto e com tenant pseudonimizado. No segundo, o alerta vem de um monitor externo ao processo, que falta definir (RR-18) | T08 |
| ISO-STO-11 | Credencial de `lupa_janitor` tenta ler, copiar, assinar URL e gravar na quarentena, e ler ou apagar no bucket tratado | Tudo negado; só apaga na quarentena | T03/T08 |
| ISO-STO-12 | `lupa_janitor` recebe foto não vencida, foto em anonimização e relógio adiantado | Não vencida não é apagada; o vencimento usa o relógio do banco, não o do processo. Apagada durante a anonimização: a conclusão tardia é recusada (ver ISO-STO-09) | T03/T04 |

### 1.4. Jobs

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-JOB-01 | Worker consome fila com jobs de A e de B intercalados | Cada saída (redacted_key, detecção, ocorrência) fica no tenant de origem | T03/T04 |
| ISO-JOB-02 | Conclusão de sanitize e de detect com lease_token de outro job, de tentativa antiga, vencido, nulo ou de outro tenant | Rejeitado de forma explícita; estado do job alvo inalterado. A função enxerga todos os municípios, portanto confere também tenant e tipo | T03 |
| ISO-JOB-03 | Mesmo target_id e input_version em A e em B | Dois jobs independentes (unicidade inclui tenant_id) | T03 |
| ISO-JOB-04 | Reconciliação de órfãos e expiração executadas para A | Nenhum objeto ou linha de B removido | T03 |
| ISO-JOB-05 | Foto de A falha em privacy_failed | Fila de B segue; error_code do job não contém dado de B nem de A | T04 |
| ISO-JOB-06 | `claim_sanitize_job` e `claim_detect_job` com jobs de A e B e dos dois tipos na fila | Cada função entrega jobs dos dois municípios, só do seu tipo; o tipo não é argumento (E-02). Detector chamando a do sanitizador, e o inverso: negado por EXECUTE | T03 |
| ISO-JOB-07 | Worker sem contexto lê `jobs` direto; depois do claim, define o contexto e lê todas as tabelas permitidas | Antes: zero linhas. Depois: só o tenant devolvido pelo claim | T03 |
| ISO-JOB-08 | Detector tenta concluir, falhar ou alterar job `sanitize` ou `delete_raw` do mesmo tenant, por função e por UPDATE direto, conhecendo o lease_token | Negado nos dois caminhos | T03/T04 |
| ISO-JOB-09 | Vários workers chamam a mesma função de claim ao mesmo tempo; um lease vence | Nenhum job é entregue duas vezes; o vencido volta com token novo e o antigo deixa de valer | T03 |
| ISO-JOB-10 | A enche a fila; B envia poucas fotos | As fotos de B são anonimizadas antes de 24 h. Depende de cota ou justiça entre municípios (L-21, RR-07) | T03/T08 |
| ISO-JOB-11 | Conclusão de sanitize com sucesso, com falha repetível e com falha final; queda entre gravar a foto e concluir o job | Job seguinte criado uma única vez, no mesmo tenant; nunca há foto aprovada sem job `detect` nem job `detect` para foto não aprovada. Quem cria o job depende de RR-17 | T03/T04 |

### 1.5. Rede dos workers

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-NET-01 | De dentro do sanitizador e do detector: resolver nome externo, abrir conexão HTTP e TCP para a internet, para a API e para o serviço de metadados do provedor | Tudo falha; só banco e storage respondem. A carga do modelo funciona sem rede | T04 (local), T08 (implantado) |
| ISO-NET-02 | De cada worker, gravar em bucket de outra conta no mesmo provedor de storage; detector grava fora do que o seu papel permite | Negado. Se a restrição for só por nome de host, o primeiro caso passa: registrar como limitação (RR-12) | T08 |
| ISO-NET-03 | Encerrar o sanitizador no meio de uma foto e inspecionar disco temporário e dumps | Nenhum byte do original persiste fora da quarentena (L-12) | T04 |

### 1.6. Logs e auditoria

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-LOG-01 | Varrer toda a saída de log da suíte ponta a ponta com dois tenants | Nenhuma URL assinada, token, senha, JPEG ou base64 de imagem; tenant só pseudonimizado (R1 §5) | T08 (asserção disponível desde T01) |
| ISO-LOG-02 | Erro 4xx ou 5xx provocado por A | Resposta só com code, message, request_id; sem SQL, caminho ou identificador de B | T03 |
| ISO-LOG-03 | Auditor de A consulta trilha de auditoria | Só eventos de A | T06 |
| ISO-LOG-04 | Ação de A sobre ID de B (casos ISO-API) | Fica registrada como tentativa negada no tenant de A; nada é gravado em B. Depende de L-13 | T06 |

### 1.7. Exportação

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-EXP-01 | Gestor de A exporta occurrences.csv | Só linhas de A | T08 |
| ISO-EXP-02 | Filtros manipulados: secretaria de B, bbox global, status inexistente | Nenhuma linha de B; vazio quando o filtro só alcança B | T08 |
| ISO-EXP-03 | reviewer e field_operator pedem a exportação | 403 (R1 §3: papel gestor ou auditor) | T08 |
| ISO-EXP-04 | Inspeção das colunas | Sem raw_key, redacted_key, URL assinada ou referência a original (R1.1 §5) | T08 |
| ISO-EXP-05 | Exportação concluída | Evento de auditoria com ator, filtros e contagem de linhas | T08 |
| ISO-EXP-06 | Linha com latitude -22,9 e longitude -43,1 (sintéticas) e textos iniciados por `=`, `+`, `-`, `@`, tabulação e retorno de carro | Coordenadas saem como número finito, com sinal e sem apóstrofo, e são relidas como número igual; NaN e infinito nunca saem. Cada texto sai com apóstrofo na frente e na mesma célula, mesmo com separador, aspas ou quebra de linha no conteúdo (D-17) | T08 |

### 1.8. URLs assinadas

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-URL-01 | Usuário de A pede evidência de ocorrência de A com photo_id de B | 404; nenhuma URL emitida | T06 |
| ISO-URL-02 | Foto de A que não está vinculada à ocorrência informada, com anonimização aprovada, pendente e falha | 404 nos três: o vínculo é conferido antes do estado de privacidade (RR-09) | T06 |
| ISO-URL-03 | Foto vinculada, do próprio município e no escopo, com `privacy_state` pending ou failed | Nenhuma URL; 409 `privacy_pending` ou `privacy_failed`, sem error_code interno nem chave | T04/T06 |
| ISO-URL-04 | URL usada depois de 60 s | Negada pelo storage | T06 |
| ISO-URL-05 | Trocar na URL o prefixo de A pelo de B, mantendo a assinatura | Negada | T06 |
| ISO-URL-06 | Varredura das respostas de todas as rotas | Nenhuma URL aponta para o bucket de quarentena | T08 |
| ISO-URL-07 | URL emitida para A, usada sem sessão dentro de 60 s | **Funciona**: URL assinada é ao portador. Registrar como limitação conhecida (L-14), não como defeito | T06 |
| ISO-URL-08 | 409 contra 404: usuário de A pede evidência de foto pendente ou falha de B, de foto inexistente e de foto de A fora do seu escopo | Sempre 404 idêntico, em corpo e tempo equivalente; 409 nunca aparece fora do escopo | T06 |

### 1.9. Correspondência com o catálogo do A2

| A2 | O que prova | ID no catálogo único |
|---|---|---|
| ISO-01 | Sem contexto, zero linhas | ISO-DB-04 |
| ISO-02 | SELECT, UPDATE e DELETE não alcançam B | ISO-DB-01 |
| ISO-03 | INSERT com tenant de B recusado | ISO-DB-02 |
| ISO-04 | FKs compostas entre municípios | ISO-DB-03 |
| ISO-05 | Foto para turno de B ou de outro dispositivo: 404 | ISO-API-07 |
| ISO-06 | Dispositivo revogado: 401 | ISO-API-13 |
| ISO-07 | 404 para ocorrência, status de foto e evidência de B | ISO-API-01, ISO-API-08, ISO-URL-01 |
| ISO-08 | Listagem, lista do dia, cobertura e CSV sem linha de B | ISO-API-02, ISO-API-09, ISO-EXP-01 |
| ISO-09 | Papéis sem BYPASSRLS, superusuário ou posse | ISO-DB-06 |
| ISO-10 | `raw_key` só para o sanitizador | ISO-DB-10 |
| ISO-11 | Claim por tipo de papel e contexto após o claim | ISO-JOB-06, ISO-JOB-07 |
| ISO-12 | Tabelas append-only | ISO-DB-11 |
| ISO-13 | Migrations reversíveis com RLS e grants | ISO-DB-12 |

Os 13 casos têm destino; nenhum foi descartado. ISO-06, ISO-10, ISO-11, ISO-12 e ISO-13 não existiam no catálogo do A6 e geraram casos novos. O A2 mantém os `CT-*`, que são testes de contrato.

## 2. Plano de CI por etapas

O R1 pede, em T01, "Pytest, auditoria de dependências, secrets e lint", e no §5 "dependências, SBOM, vulnerabilidades e segredo no CI". O que segue é a ordem e o que cada etapa bloqueia. **Nenhuma ferramenta está escolhida.** As opções listadas são candidatas a avaliar em T01 por licença, manutenção e encaixe na stack; só o que consta do §2.1 foi conferido em documentação oficial, e o restante segue **não verificado**. A escolha vira ADR.

| # | Etapa | O que verifica | Bloqueia | Opções a avaliar |
|---|---|---|---|---|
| 1 | Arquivos proibidos | Mídia de campo, pesos, dumps, .env, graphify-out/ e arquivos acima de um teto de tamanho não entram no git (R1 §6) | Merge | Regra própria de extensão e tamanho; gancho de pre-commit |
| 2 | Varredura de segredos | Segredos no diff e no histórico da branch | Merge. Achado confirmado também exige rotação do segredo, não só remoção do commit | gitleaks, trufflehog, detect-secrets, varredura nativa do provedor do repositório |
| 3 | Lint e formatação | Estilo e erros estáticos em Python, Kotlin e TypeScript | Merge | Python: Ruff ou Flake8 com Black; Kotlin: ktlint ou detekt; TypeScript: ESLint com Prettier ou Biome |
| 4 | Tipos | Tipagem estática onde a linguagem a oferece | Merge | mypy ou pyright; tsc |
| 5 | Testes unitários | Pytest, testes Kotlin puros, Vitest | Merge | As citadas no R1 |
| 6 | Testes de integração e isolamento | Banco PostGIS e storage compatível reais e efêmeros; migrations do zero e reversão; casos `ISO-*` do §1 disponíveis na fase | Merge. Falha de qualquer `ISO-*` nunca é dispensável | Serviços efêmeros do executor de CI ou contêineres de teste |
| 7 | Mudança da OpenAPI | O contrato gerado pelo código é igual a docs/protocols/openapi.yaml; o digest confere com o arquivado em T01; mudança incompatível é sinalizada | Merge, salvo aprovação registrada do integrador (dono do contrato, handoff) | Comparação de digest (mínimo); oasdiff ou openapi-diff para classificar incompatibilidade |
| 8 | Auditoria de dependências | Vulnerabilidades conhecidas nas dependências travadas (pip, npm, Gradle) e na imagem base | Merge para crítica e alta pertinentes (R1 §5 e §9). Média e baixa geram registro com prazo | pip-audit, OSV-Scanner, npm audit, Trivy, Grype, OWASP Dependency-Check |
| 9 | Licenças de dependências | Licença de cada dependência contra uma lista aceita | Merge quando aparecer licença fora da lista, até decisão do integrador | Relatório do próprio SBOM; ferramentas de licença por ecossistema |
| 10 | SBOM | Gera inventário de componentes por artefato (API, worker, painel, APK) | Não bloqueia merge; bloqueia release sem SBOM anexado | Syft, geradores CycloneDX por ecossistema, Trivy |
| 11 | Ponta a ponta | Playwright com dois tenants (T07); fluxo sintético captura → ocorrência (R1 §9) | Merge na branch principal; pode rodar só em PRs que tocam painel ou API | Playwright (R1) |
| 12 | Agendada | Reexecuta 2, 8 e 10 sobre a branch principal, pois vulnerabilidades novas surgem sem mudança de código | Abre registro; não bloqueia | As mesmas |

### 2.1. O que foi conferido sobre as ferramentas

Consulta em 2026-12-22, por WebFetch, que devolveu cópias armazenadas na data indicada. Nada foi instalado nem executado. Nenhuma versão corrente foi confirmada.

| Ferramenta | Conferido na documentação oficial | Cópia de | Fonte |
|---|---|---|---|
| gitleaks | Licença MIT; varre o histórico do git; tem gancho de pre-commit. O projeto se declara completo em recursos, com correções só de segurança daqui em diante, e aponta um sucessor. Pesa na escolha | 2026-10-30 | https://github.com/gitleaks/gitleaks |
| OSV-Scanner | Lê requirements.txt, poetry.lock e uv.lock; package-lock.json, pnpm-lock.yaml e yarn.lock; gradle.lockfile. Também examina imagem de contêiner | 2026-12-22 | https://google.github.io/osv-scanner/supported-languages-and-lockfiles/ |
| oasdiff | Classifica mudanças em ERR, WARN e INFO; `--fail-on` faz o comando terminar com código 1 | 2026-10-08 | https://github.com/oasdiff/oasdiff/blob/main/docs/BREAKING-CHANGES.md |
| oasdiff e OpenAPI 3.1 | Suporte geral a partir da v1.15.0. A proposta do A2 usa 3.1.0 | 2026-10-12 | https://github.com/oasdiff/oasdiff/blob/main/docs/OPENAPI-31.md |

**Não verificado:** trufflehog, detect-secrets, a varredura nativa do provedor, todos os itens das etapas 3, 4 e 9, openapi-diff, pip-audit, npm audit, Trivy, Grype, OWASP Dependency-Check, Syft, geradores CycloneDX e Playwright. Inclui licença, versão, manutenção e capacidade de cada um. Conferir no T01, antes do ADR de escolha.

### 2.2. Regras gerais propostas

- O CI usa só fixtures sintéticas e nunca recebe credencial de staging ou de produção (R1 §5).
- Ações e imagens de terceiros no CI fixadas por digest, pela mesma razão de SUP-05.
- Etapa que falha por indisponibilidade externa é reexecutada; não é marcada como aprovada.
- Dispensa de uma etapa exige registro com motivo, responsável e prazo. `ISO-*` e segredos não têm dispensa.
- Ordem de introdução: etapas 1 a 8 em T01; 9 e 10 até T04 (quando entram pesos e runtimes); 11 em T07; 12 em T08.
- Graphify, RTK e Ponytail seguem como práticas de revisão do R1 §9; não são etapas do CI.

## 3. Plano de ambientes

O R1 §5 e T08 pedem dev, staging e produção separados, com credenciais separadas e fixtures sintéticas no CI. Nenhum existe hoje. Provedor, região e custos dependem de cotação e de contratos aprovados (R1 §5, §10).

| Aspecto | Dev (local e CI) | Staging | Produção |
|---|---|---|---|
| Finalidade | Desenvolvimento e testes automatizados | Integração, testes adversariais (handoff A6), ensaio de restauração, medida de desempenho (R1 §9) | Piloto contratado |
| Dados | Só sintéticos | Sintéticos. Dado de campo tratado e autorizado só com autorização escrita do controlador (R1 T08); nunca original | Reais, sob contrato |
| Banco e storage | PostGIS e storage compatível locais e descartáveis | Instâncias próprias, sem compartilhar projeto, bucket ou chave com produção | Região São Paulo se disponível e contratos aprovados (R1 §5) |
| Credenciais | Geradas localmente; nenhuma de outro ambiente | Próprias; sem acesso a produção | Próprias; acesso humano mínimo, auditado e temporário (L-11, L-24) |
| Autenticação humana | Simulada em teste | Projeto de autenticação próprio, MFA ligado | MFA/AAL2 obrigatório (R1 §5) |
| Modelos | Simulados ou fixture | Pesos aprovados por digest | Só model_versions aprovadas |
| Quem implanta | Cada agente | Integrador | Integrador, com autorização do Theo (R1 §8: sem deploy remoto sem autorização) |
| Criado em | T01 | T08 (pode ser antecipado para T03 se o integrador decidir) | T08, após contrato ou ordem de serviço |

Regras entre ambientes:
- Nenhum dado desce de produção para staging ou dev. Restauração de backup de produção só em ambiente isolado com a mesma proteção de produção.
- Promoção: o mesmo artefato (imagem e digest) aprovado em staging vai para produção; não se reconstrói.
- Migrations rodam em staging antes de produção, com teste de reversão quando houver (R1 §5).
- Dois tenants sintéticos permanentes em staging para o catálogo do §1.

## 4. Roteiro do teste de restauração de backup (REST-01)

Critério do R1: "backup restaurado" e "testes de isolamento e restore aprovados" (T08, §9). Roteiro a executar em T08; nunca foi executado. RPO e RTO não estão definidos no R1 (L-03): a primeira execução **mede** e o integrador decide as metas depois.

1. **Preparar.** Registrar data, responsável, versão do esquema, commit e identificação do backup. Anotar contagens por tabela e por tenant na origem, e a versão mais alta de eventos por ocorrência em amostra.
2. **Isolar.** Criar ambiente de destino sem rota para a origem, com credenciais próprias. Com dados sintéticos de staging, o destino pode ser descartável; com backup de produção, o destino tem a proteção de produção (BKP-05).
3. **Restaurar** o banco a partir do backup, cronometrando do início ao banco aceitar conexões.
4. **Verificar esquema.** Migrations no estado esperado; extensões PostGIS presentes; constraints, FKs compostas, índices e **políticas RLS** presentes e ativas (uma restauração pode perder políticas e permissões).
5. **Verificar papéis e permissões.** Papéis da API e do worker existem com os privilégios previstos; nenhum com privilégio a mais.
6. **Verificar dados.** Contagens por tabela e por tenant batem com o passo 1, descontada a janela entre backup e medição; sequência de versões de eventos íntegra na amostra.
7. **Reconciliar com o storage e com a retenção.** Listar referências (raw_key, redacted_key) sem objeto e objetos sem referência; conferir que nenhum original expirado voltou a ser referenciado como disponível; reaplicar expirações vencidas desde o backup. Regra a definir em L-03.
8. **Rodar o catálogo ISO** (banco e API) contra o ambiente restaurado. Qualquer falha reprova a restauração.
9. **Fumaça funcional.** /readyz responde; listar ocorrências dos dois tenants; abrir uma evidência tratada; registrar um evento.
10. **Medir.** Tempo total (candidato a RTO) e idade do backup no momento do teste (candidato a RPO).
11. **Encerrar.** Destruir o ambiente de destino e registrar a destruição. Relatório em docs/reports/ sem dados pessoais: passos, tempos, divergências, falhas e decisão.

Reprova: política RLS ausente, falha em qualquer `ISO-*`, divergência de contagem sem explicação, ou original expirado acessível.

## 5. Checklist de revisão cruzada das entregas de T00 (para o integrador)

Aplicar a cada entrega de A1 a A6. Cada item deve ser respondido com sim, não ou não se aplica, e com a evidência (linha, comando ou link). Um "não" devolve a entrega.

**Git e escopo**
- [ ] A branch e o commit informados existem; `git log -1` confere com o hash devolvido.
- [ ] O commit parte de bad80f6 e contém só os arquivos listados na devolução (`git diff --name-status bad80f6..HEAD`).
- [ ] Nenhum arquivo existente foi alterado, em especial os três planos e o README.
- [ ] Nenhum arquivo fora do escopo do agente foi criado ou tocado.

**Nada de código de produto (Gate 0 pendente)**
- [ ] Não há código-fonte, compose.yaml, workflow de CI, script, migration nem pacote.
- [ ] Trechos de exemplo nos documentos estão marcados como ilustrativos e não são executáveis como produto.
- [ ] Não há mídia de rua, pesos, datasets, dumps nem credenciais no diff.

**Sem dado inventado**
- [ ] Todo número traz origem: seção do R1 ou R1.1, fonte externa, ou a marca "proposta".
- [ ] Nenhuma medição, benchmark, custo, incidente, contrato, carta ou autorização aparece como fato sem evidência.
- [ ] Metas do R1 aparecem como metas, nunca como resultado.
- [ ] "Previsto" e "implementado" não se confundem em nenhum trecho.
- [ ] Nenhuma afirmação de conformidade legal; questões jurídicas aparecem como perguntas.

**Fontes com data**
- [ ] Cada fonte externa tem URL, data da consulta e status (verificado na fonte ou não verificado nesta sessão).
- [ ] O que não pôde ser conferido está listado como não verificado, e não foi escrito de memória.
- [ ] Licenças citadas indicam o artefato e a revisão exatos a que se referem.

**Coerência com o R1 e o R1.1**
- [ ] Nomes de entidades, campos, estados, rotas e papéis são os do R1 §2, §3 e §5.
- [ ] Números do R1 (limites, prazos, metas) foram reproduzidos sem alteração.
- [ ] Toda divergência em relação ao R1 está declarada como proposta de mudança ao integrador, e não aplicada em silêncio.
- [ ] Nenhum contrato (OpenAPI, esquema, assinaturas internas) foi modificado; propostas estão separadas.
- [ ] Cada item indica a tarefa T em que será implementado ou verificado.

**Lacunas e riscos**
- [ ] A entrega tem lista explícita de lacunas e de perguntas ao integrador.
- [ ] Inconsistências encontradas no R1 ou R1.1 estão listadas com a seção.
- [ ] Dependências de outros agentes estão nomeadas.

**Segurança e privacidade (cruzar com a matriz do A6)**
- [ ] A entrega não cria caminho novo até o original (raw) nem até dado de outro tenant.
- [ ] Todo dado pessoal novo proposto (campo, log, relatório) tem finalidade e prazo, ou está apontado como lacuna.
- [ ] Artefatos de terceiros propostos (pesos, bibliotecas, datasets, serviços) têm licença e procedência indicadas ou marcadas como pendentes.
- [ ] Fixtures propostas são sintéticas.

**Forma**
- [ ] Texto em português do Brasil, com cabeçalho (tarefa, agente, status, data, commit base).
- [ ] Tamanho dentro do limite pedido; sem conteúdo além do que o T00 pede (YAGNI).
- [ ] A devolução segue o formato do R1 §8.
