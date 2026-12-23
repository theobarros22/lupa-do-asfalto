# Lupa do Asfalto — plano de CI, ambientes e testes de isolamento (T00)

- **Tarefa:** T00 (preparação de T01 e T08)
- **Agente:** A6 — Segurança/QA/Infra
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22
- **Commit base:** bad80f6

Fontes: [plano R1](../../superpowers/plans/lupa-do-asfalto-r1.md), [complemento R1.1](../../superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) e [handoff](../../superpowers/plans/lupa-do-asfalto-handoff-r1.md). Ameaças e lacunas (`L-*`) estão em [a6-matriz-de-ameacas.md](a6-matriz-de-ameacas.md).

**Este documento descreve; não implementa.** Não há workflow, compose, script, ambiente nem teste executado. Nenhum resultado abaixo foi observado: "resultado esperado" é o critério que o teste futuro deverá verificar.

## 1. Catálogo de testes de isolamento entre dois municípios

Cenário comum: municípios **A** e **B**, criados por fixture sintética, cada um com secretaria, usuários de cada papel (municipal_admin, reviewer, field_operator, auditor), um dispositivo, um turno, fotos, detecções e ocorrências. Os dois têm dados **na mesma posição geográfica** e, onde o esquema permitir, com os **mesmos UUIDs** de foto e turno. Todos os dados são sintéticos (R1 §5).

Regra de resposta (R1 §3): objeto de outro tenant responde **404, nunca 403**, e a resposta é indistinguível da de um ID inexistente. 401 e 403 ficam para falha de autenticação e de permissão dentro do próprio tenant.

### 1.1. API

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-API-01 | Usuário de A pede GET /v1/occurrences/{id} com ID de B | 404; corpo e tempo de resposta equivalentes aos de ID inexistente | T06 |
| ISO-API-02 | Usuário de A lista /v1/occurrences com bbox que cobre os dois municípios | Só ocorrências de A; cursor não percorre linhas de B | T06 |
| ISO-API-03 | Usuário de A envia POST /v1/occurrences/{id}/events para ocorrência de B | 404; nenhum evento criado; versão de B inalterada | T06 |
| ISO-API-04 | Requisição traz tenant_id de B no corpo, na query ou em cabeçalho | Rejeitada ou ignorada (R1 §3 admite as duas; fixar em T01); nenhum efeito em B | T01 |
| ISO-API-05 | Token com papel ou tenant alterado em user_metadata | Autorização segue a membership do banco; sem ganho de acesso | T06 |
| ISO-API-06 | Usuário com membership desativada e token ainda válido | Acesso negado sem dados (código a fixar em T01; R1 §3 indica 403 para permissão) | T06 |
| ISO-API-07 | Dispositivo de A envia foto para turno de B, ou para turno de outro dispositivo de A | 404; nenhum objeto gravado na quarentena | T03 |
| ISO-API-08 | Dispositivo de A pede GET /v1/photos/{id}/status de foto de B | 404 | T03 |
| ISO-API-09 | Usuário de A chama /v1/coverage e /v1/day-list | Só turnos, trajetos e ocorrências de A | T06 |
| ISO-API-10 | Dentro de A: reviewer da secretaria X em ocorrência da secretaria Y; field_operator em ocorrência não atribuída | Negado. O R1 não fixa se é 403 ou 404 dentro do mesmo tenant; decidir em T01 | T06 |
| ISO-API-11 | Dispositivo de B envia foto com o mesmo photo_id já usado em A | B recebe 202 de foto nova; nunca 200 de duplicata nem 409; nada revela a existência em A | T03 |
| ISO-API-12 | Varredura: para cada rota da OpenAPI com parâmetro de ID, repetir o pedido de A com ID de B | 404 em todas; rota nova sem caso de teste faz a suíte falhar | T08 |

### 1.2. Banco e RLS

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-DB-01 | Com o contexto de A, SELECT em cada tabela que tem tenant_id | Zero linhas de B. A lista de tabelas vem do catálogo; tabela com tenant_id e sem política faz o teste falhar | T01 |
| ISO-DB-02 | Com o contexto de A, INSERT ou UPDATE com tenant_id de B | Negado pela política | T01 |
| ISO-DB-03 | Inserir filho de A apontando para pai de B (foto → turno, detecção → foto, observação → ocorrência) | Violação da FK composta (tenant_id, id) | T01 |
| ISO-DB-04 | Conexão do papel da API sem contexto de tenant | Zero linhas ou erro; nunca todas as linhas | T01 |
| ISO-DB-05 | Mesma conexão do pool atende A e, em seguida, B | O contexto de A não sobrevive; B não vê A. Depende de L-01 | T01 |
| ISO-DB-06 | Inspeção do catálogo: papel da API e papel do worker | Nenhum é dono das tabelas nem ignora RLS, salvo exceção registrada em ADR (L-01) | T01 |
| ISO-DB-07 | Detecções de A e de B na mesma coordenada entram na associação | Duas ocorrências, uma por tenant; nenhuma união cruzada (R1 §9) | T05 |
| ISO-DB-08 | Usuário de A consulta municipalities e model_versions | Não lista outros municípios. Política a definir (L-02) | T01 |
| ISO-DB-09 | Consultas com join (ocorrência ↔ observação ↔ detecção ↔ foto) e busca, no contexto de A | Nada de B em nenhuma junção (R1 §5) | T06 |

### 1.3. Storage

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-STO-01 | Credencial da API tenta ler ou listar o bucket de quarentena | Negado; a API só grava na quarentena (R1 §5: só o sanitizador lê raw) | T03 |
| ISO-STO-02 | Credencial do detector tenta ler a quarentena | Negado; lê apenas o bucket tratado | T04 |
| ISO-STO-03 | Credencial que assina URLs para o painel tenta assinar objeto da quarentena | Negado | T06 |
| ISO-STO-04 | Acesso anônimo a objeto e listagem anônima dos dois buckets | Negado | T01 |
| ISO-STO-05 | Inspeção das chaves de objeto geradas na suíte | Prefixo do tenant correto; parte aleatória; sem coordenada, nome, placa ou sequência previsível | T03 |
| ISO-STO-06 | Sanitizador processando foto de A | Grava só sob o prefixo de A no bucket tratado | T04 |

### 1.4. Jobs

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-JOB-01 | Worker consome fila com jobs de A e de B intercalados | Cada saída (redacted_key, detecção, ocorrência) fica no tenant de origem | T03/T04 |
| ISO-JOB-02 | complete_job com lease_token de outro job ou de tentativa antiga | Rejeitado; estado do job alvo inalterado | T03 |
| ISO-JOB-03 | Mesmo target_id e input_version em A e em B | Dois jobs independentes (unicidade inclui tenant_id) | T03 |
| ISO-JOB-04 | Reconciliação de órfãos e expiração executadas para A | Nenhum objeto ou linha de B removido | T03 |
| ISO-JOB-05 | Foto de A falha em privacy_failed | Fila de B segue; error_code do job não contém dado de B nem de A | T04 |

### 1.5. Logs e auditoria

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-LOG-01 | Varrer toda a saída de log da suíte ponta a ponta com dois tenants | Nenhuma URL assinada, token, senha, JPEG ou base64 de imagem; tenant só pseudonimizado (R1 §5) | T08 (asserção disponível desde T01) |
| ISO-LOG-02 | Erro 4xx ou 5xx provocado por A | Resposta só com code, message, request_id; sem SQL, caminho ou identificador de B | T03 |
| ISO-LOG-03 | Auditor de A consulta trilha de auditoria | Só eventos de A | T06 |
| ISO-LOG-04 | Ação de A sobre ID de B (casos ISO-API) | Fica registrada como tentativa negada no tenant de A; nada é gravado em B. Depende de L-13 | T06 |

### 1.6. Exportação

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-EXP-01 | Gestor de A exporta occurrences.csv | Só linhas de A | T08 |
| ISO-EXP-02 | Filtros manipulados: secretaria de B, bbox global, status inexistente | Nenhuma linha de B; vazio quando o filtro só alcança B | T08 |
| ISO-EXP-03 | reviewer e field_operator pedem a exportação | 403 (R1 §3: papel gestor ou auditor) | T08 |
| ISO-EXP-04 | Inspeção das colunas | Sem raw_key, redacted_key, URL assinada ou referência a original (R1.1 §5) | T08 |
| ISO-EXP-05 | Exportação concluída | Evento de auditoria com ator, filtros e contagem de linhas | T08 |

### 1.7. URLs assinadas

| ID | Cenário | Resultado esperado | T |
|---|---|---|---|
| ISO-URL-01 | Usuário de A pede evidência de ocorrência de A com photo_id de B | 404; nenhuma URL emitida | T06 |
| ISO-URL-02 | Foto de A que não está vinculada à ocorrência informada | 404 | T06 |
| ISO-URL-03 | Foto em privacy_failed, ou sem aprovação de anonimização registrada | Nenhuma URL (código a fixar em T01) | T04/T06 |
| ISO-URL-04 | URL usada depois de 60 s | Negada pelo storage | T06 |
| ISO-URL-05 | Trocar na URL o prefixo de A pelo de B, mantendo a assinatura | Negada | T06 |
| ISO-URL-06 | Varredura das respostas de todas as rotas | Nenhuma URL aponta para o bucket de quarentena | T08 |
| ISO-URL-07 | URL emitida para A, usada sem sessão dentro de 60 s | **Funciona**: URL assinada é ao portador. Registrar como limitação conhecida (L-14), não como defeito | T06 |

## 2. Plano de CI por etapas

O R1 pede, em T01, "Pytest, auditoria de dependências, secrets e lint", e no §5 "dependências, SBOM, vulnerabilidades e segredo no CI". O que segue é a ordem e o que cada etapa bloqueia. **Nenhuma ferramenta está escolhida.** As opções listadas são candidatas a avaliar em T01 por licença, manutenção e encaixe na stack; nada sobre elas foi verificado nesta sessão. A escolha vira ADR.

| # | Etapa | O que verifica | Bloqueia | Opções a avaliar |
|---|---|---|---|---|
| 1 | Arquivos proibidos | Mídia de campo, pesos, dumps, .env, graphify-out/ e arquivos acima de um teto de tamanho não entram no git (R1 §6) | Merge | Regra própria de extensão e tamanho; gancho de pre-commit |
| 2 | Varredura de segredos | Segredos no diff e no histórico da branch | Merge. Achado confirmado também exige rotação do segredo, não só remoção do commit | gitleaks, trufflehog, detect-secrets, varredura nativa do provedor do repositório |
| 3 | Lint e formatação | Estilo e erros estáticos em Python, Kotlin e TypeScript | Merge | Python: Ruff ou Flake8 com Black; Kotlin: ktlint ou detekt; TypeScript: ESLint com Prettier ou Biome |
| 4 | Tipos | Tipagem estática onde a linguagem a oferece | Merge | mypy ou pyright; tsc |
| 5 | Testes unitários | Pytest, testes Kotlin puros, Vitest | Merge | As citadas no R1 |
| 6 | Testes de integração e isolamento | Banco PostGIS e storage compatível reais e efêmeros; migrations do zero e reversão; catálogo ISO-DB, ISO-API, ISO-STO, ISO-JOB disponíveis na fase | Merge. Falha de qualquer `ISO-*` nunca é dispensável | Serviços efêmeros do executor de CI ou contêineres de teste |
| 7 | Mudança da OpenAPI | O contrato gerado pelo código é igual a docs/protocols/openapi.yaml; o digest confere com o arquivado em T01; mudança incompatível é sinalizada | Merge, salvo aprovação registrada do integrador (dono do contrato, handoff) | Comparação de digest (mínimo); oasdiff ou openapi-diff para classificar incompatibilidade |
| 8 | Auditoria de dependências | Vulnerabilidades conhecidas nas dependências travadas (pip, npm, Gradle) e na imagem base | Merge para crítica e alta pertinentes (R1 §5 e §9). Média e baixa geram registro com prazo | pip-audit, OSV-Scanner, npm audit, Trivy, Grype, OWASP Dependency-Check |
| 9 | Licenças de dependências | Licença de cada dependência contra uma lista aceita | Merge quando aparecer licença fora da lista, até decisão do integrador | Relatório do próprio SBOM; ferramentas de licença por ecossistema |
| 10 | SBOM | Gera inventário de componentes por artefato (API, worker, painel, APK) | Não bloqueia merge; bloqueia release sem SBOM anexado | Syft, geradores CycloneDX por ecossistema, Trivy |
| 11 | Ponta a ponta | Playwright com dois tenants (T07); fluxo sintético captura → ocorrência (R1 §9) | Merge na branch principal; pode rodar só em PRs que tocam painel ou API | Playwright (R1) |
| 12 | Agendada | Reexecuta 2, 8 e 10 sobre a branch principal, pois vulnerabilidades novas surgem sem mudança de código | Abre registro; não bloqueia | As mesmas |

Regras gerais propostas:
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
