# Lupa do Asfalto — matriz de ameaças (T00)

- **Tarefa:** T00 (preparação de T01 e T08)
- **Agente:** A6 — Segurança/QA/Infra
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22
- **Commit base:** bad80f6

Fontes: [plano R1](../../superpowers/plans/lupa-do-asfalto-r1.md), [complemento R1.1](../../superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) e [handoff](../../superpowers/plans/lupa-do-asfalto-handoff-r1.md).

## 1. Como ler

- **Nada aqui está implementado.** Não existe código, ambiente, teste executado nem incidente registrado. "Controle previsto" é o que o R1 ou o R1.1 escreve como intenção; só vira controle depois do teste indicado passar na tarefa T indicada.
- **Status:** `previsto` = o plano define o controle; `parcial` = o plano define parte e o restante está na lista de lacunas (§3); `lacuna` = o plano não define controle.
- **Severidade** é proposta do A6 (Crítica, Alta, Média, Baixa) pelo pior impacto plausível, sem medição. O integrador e o controlador podem rever.
- **Testes:** `ISO-*` estão no catálogo de isolamento em [a6-plano-de-ci-e-isolamento.md](a6-plano-de-ci-e-isolamento.md); `SEC-*` estão no §2.14 deste documento. `—` significa que não há teste possível enquanto a lacuna não for decidida.
- Este documento não afirma conformidade com a LGPD nem com qualquer norma. As questões jurídicas estão no §5 como perguntas.

## 2. Matriz por componente

### 2.1. App Android e spool

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| APP-01 | Aparelho furtado ou perdido com fotos originais no spool (até 8 GB, R1 §4) | Exposição de rostos, placas e trajetos sem anonimização | Armazenamento interno privado, "criptografado conforme avaliação, chaves e limpeza" (R1 §5); revogação do dispositivo (R1 §3) | SEC-01 | T02 | Alta | parcial (L-08) |
| APP-02 | Extração do segredo do dispositivo (root, backup do sistema, engenharia reversa do APK) | Envio de fotos em nome do dispositivo | Segredo no Android Keystore; nenhum segredo fixo de servidor no APK (R1 §5) | SEC-02 | T02 | Alta | previsto |
| APP-03 | APK adulterado ou instalado por canal não controlado; chave de assinatura comprometida | Captura fora das regras, exfiltração de fotos | Não definido | — | T02/T08 | Alta | lacuna (L-09) |
| APP-04 | Interceptação do tráfego em rede do pátio ou Wi-Fi público | Vazamento de fotos originais e de token | TLS (R1 §5) | SEC-03 | T02 | Média | parcial (L-18) |
| APP-05 | Captura fora de turno ou sem conhecimento do motorista; áudio | Tratamento sem transparência | Turno por ação explícita, serviço foreground com notificação, aviso visível, sem áudio (R1 §1 R1, §4) | SEC-04 | T02 | Média | previsto |
| APP-06 | Spool cheio apaga itens ou fica indefinidamente no aparelho | Perda de evidência ou retenção sem prazo no aparelho | Teto de spool e pausa com alerta; nunca apagar em silêncio (R1 §4); "prazo e limite operacionais definidos" para a fila offline (R1 §5), sem número | SEC-05 | T02 | Média | parcial (L-19) |
| APP-07 | Rota, velocidade e horários do motorista usados para vigiar o trabalhador | Uso além da finalidade | "Nenhum uso de dados ou mapas para vigiar pessoas" (R1 §5) é declaração, sem controle técnico; /v1/coverage expõe turnos e trajetos | — | T06/T08 | Alta | lacuna (L-06) |

### 2.2. Cadastro e token de dispositivo

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| DEV-01 | Adivinhação ou reuso do código de cadastro | Dispositivo falso dentro de um município | Código de uso único, validade curta, emitido por gestor (R1 §3); rate limit (R1 §5) | SEC-06 | T03 | Alta | previsto |
| DEV-02 | Token de dispositivo roubado e reutilizado | Envio de fotos falsas até expirar | Token curto restrito a tenant e dispositivo; revogação por revoked_at (R1 §3, §5) | SEC-07 | T03 | Alta | previsto |
| DEV-03 | Dispositivo legítimo envia foto forjada ou GPS falso (mock location, replay) | Ocorrências falsas, ordens de serviço indevidas, contaminação do treino | Digest, tolerância de relógio e intervalo geográfico (R1 §3); revisão humana (R1 §1). Sem atestação do aparelho nem detecção de localização simulada | SEC-08 | T03 | Média | parcial (L-10) |
| DEV-04 | Banco vazado expõe credenciais de dispositivo | Personificação em massa | Só key_hash é armazenado (R1 §3). Algoritmo não definido | SEC-09 | T01 | Média | parcial (L-20) |

### 2.3. API de ingestão

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| ING-01 | Upload malicioso: bomba de descompressão, arquivo que não é JPEG, polyglot | Queda do serviço, exploração do decodificador | Streaming com limite, magic bytes, MIME, 5 MiB, 12 MP, decode sob limite (R1 §2 passo 3, §3, §5) | SEC-10 | T03 | Alta | previsto |
| ING-02 | Cliente informa tenant_id ou caminho de objeto | Gravação em outro município, path traversal | API rejeita ou deriva tenant da identidade; chaves de objeto aleatórias por tenant (R1 §3, §5) | ISO-API-04, SEC-11 | T01/T03 | Crítica | previsto |
| ING-03 | Dispositivo envia para turno de outro dispositivo ou tenant | Mistura de evidência | Escopo "device proprietário"; FK composta (R1 §3) | ISO-API-07 | T03 | Alta | previsto |
| ING-04 | Reenvio concorrente ou conteúdo divergente com o mesmo ID | Duplicata ou substituição de evidência | Idempotência por ID e digest; 409 em divergência (R1 §2 passo 3) | SEC-12 | T03 | Média | previsto |
| ING-05 | Inundação de uploads por dispositivo comprometido | Custo de storage e fila parada | Rate limit, limite de lote, 429 (R1 §3, §5). Sem cota por tenant ou dispositivo | SEC-13 | T03 | Média | parcial (L-21) |
| ING-06 | Mensagem de erro revela SQL, caminho ou existência de objeto de outro tenant | Enumeração | Erro JSON só com code, message, request_id; 404 fora do escopo (R1 §3) | ISO-API-01, ISO-LOG-02 | T01/T03 | Média | previsto |

### 2.4. Bucket de quarentena (originais)

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| QUA-01 | Leitura do original por API, painel, detector ou suporte | Exposição de terceiros sem anonimização | Bucket privado sem ACL pública; só o sanitizador lê raw; permissões distintas por função (R1 §5) | ISO-STO-01 a 04 | T03/T08 | Crítica | previsto |
| QUA-02 | Original fica além de 24 h (worker parado, lifecycle falho, versão antiga do objeto) | Retenção acima da política | raw_expires_at, remoção idempotente e lifecycle; atenção a versionamento; alerta de idade da quarentena (R1 §2, §5, T08) | SEC-14 | T03/T08 | Alta | parcial (L-04) |
| QUA-03 | Foto com privacy_failed: destino do original | Original retido sem prazo, ou revisão humana de imagem não anonimizada | R1 §5 restringe leitura ao sanitizador; R1.1 §2 desenha "Quarentena e revisão" sem dizer quem revê nem por quanto tempo | — | T04 | Alta | lacuna (L-04) |
| QUA-04 | "Acesso de incidente" ao raw usado sem controle | Acesso indevido difícil de detectar | "Documentado e limitado" (R1 §5), sem procedimento | — | T08 | Alta | lacuna (L-11) |
| QUA-05 | Original em disco sem criptografia em repouso; backup inclui o raw | Exposição por acesso à infraestrutura | "Não fazer backup normal do bucket raw" (R1 §5). Criptografia em repouso não mencionada | SEC-15 | T08 | Alta | parcial (L-07) |

### 2.5. Worker de anonimização

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| ANO-01 | Rosto ou placa não detectados (falso negativo) | Imagem identificável chega ao painel, ao treino ou ao CSV | Expansão de caixas, gate de 0 em 500 auditadas, auditoria amostral, revisão antes da exibição no piloto (R1 §4, §9; R1.1 §4, §5). O gate é amostral, não garantia | SEC-16 | T04 | Crítica | previsto (risco residual declarado) |
| ANO-02 | Falha silenciosa: um dos dois detectores não carrega e a saída é tratada como "sem rostos" | Publicação de imagem não tratada | Inicialização e verificação dos dois detectores; resposta vazia distinta de erro; falha bloqueia (R1.1 §1, §4) | SEC-17 | T04 | Crítica | previsto |
| ANO-03 | Borrão reversível ou metadado remanescente (EXIF, miniatura embutida) | Reidentificação | Remoção de EXIF e metadados, recodificação, ocultação opaca "onde apropriado" (R1 §2, §5; R1.1 §4). Critério para opaco não definido | SEC-18 | T04 | Alta | parcial (L-22) |
| ANO-04 | JPEG explora falha do decodificador dentro do worker | Execução de código no processo que lê todos os originais | Decode sob limite; permissões distintas (R1 §5). Sem isolamento de rede ou sandbox definidos para o worker | SEC-19 | T04/T08 | Alta | parcial (L-12) |
| ANO-05 | Cópias do original em disco temporário, cache ou dump de falha do worker | Original fora da política de 24 h | Não definido | — | T04 | Média | lacuna (L-12) |
| ANO-06 | Reprocessamento com versão de modelo de privacidade não aprovada | Regressão de anonimização | Aprovação registra versão e configuração; versão não aprovada bloqueia (R1.1 §2, §4) | SEC-20 | T04 | Alta | previsto |

### 2.6. Worker de detecção

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| DET-01 | Detector recebe imagem não tratada | Inferência sobre dado pessoal bruto | Detector lê só o JPEG tratado apto (R1 §2 passo 5; R1.1 §2) | ISO-STO-02, SEC-21 | T04 | Alta | previsto |
| DET-02 | Saída malformada do modelo (NaN, caixa fora de limite, classe extra, milhares de caixas) | Dados corrompidos, negação de serviço | Validação de classe, formato, número finito, limites e tamanho (R1 §2 passo 5, §3) | SEC-22 | T04 | Média | previsto |
| DET-03 | Troca de modelo sem avaliação, ou sem volta | Queda de qualidade, ocorrências falsas | Avaliação congelada antes de substituir; rollback por digest; detecções imutáveis (R1 §2 passo 8, §4) | SEC-23 | T04/T08 | Média | previsto |
| DET-04 | Revisões humanas erradas ou maliciosas contaminam o treino | Degradação gradual do modelo | Revisão de 10% por segunda pessoa; aprovação do lote (R1 §4) | — | T04 | Baixa | previsto |

### 2.7. Banco e isolamento entre municípios

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| DB-01 | Consulta sem filtro de tenant devolve dados de outro município | Vazamento entre clientes | tenant_id NOT NULL, FKs compostas, RLS, papéis restritos, sem service role genérica (R1 §3, §5) | ISO-DB-01 a 04, 09 | T01 | Crítica | previsto |
| DB-02 | Contexto de tenant vaza entre requisições pelo pool de conexões | Vazamento intermitente, difícil de reproduzir | Não definido: o R1 pede RLS mas não diz como a API fixa o tenant por transação | ISO-DB-05 | T01 | Crítica | lacuna (L-01) |
| DB-03 | Worker precisa ler a fila de todos os tenants e passa a ser um papel que ignora RLS | Um defeito no worker cruza municípios | "Permissões de banco distintas" para API e worker (R1 §2), sem desenho | ISO-JOB-01, ISO-DB-06 | T01/T03 | Crítica | lacuna (L-01) |
| DB-04 | Tabelas sem tenant_id (municipalities, model_versions) expostas a qualquer usuário | Lista de clientes e configurações visível a concorrentes | Não definido | ISO-DB-08 | T01 | Média | lacuna (L-02) |
| DB-05 | Usuário com vínculo em dois municípios; tenant ativo escolhido pelo cliente | Ação gravada no município errado | Membership ativa validada; não confiar em tenant vindo da UI (R1 §5). Seleção de tenant ativo não definida | ISO-API-05 | T01/T06 | Alta | parcial (L-02) |
| DB-06 | Deduplicação une ocorrências de cidades diferentes | Evidência cruzada | Associação só dentro do tenant (R1 §2 passo 6, §4) | ISO-DB-07 | T05 | Alta | previsto |
| DB-07 | Edição ou remoção de eventos e auditoria | Perda de rastreabilidade | occurrence_events append-only (R1 §2). Para audit_events o R1 não diz append-only nem quem pode escrever | SEC-24 | T01/T06 | Alta | parcial (L-13) |
| DB-08 | Migração derruba política RLS ou cria tabela sem política | Isolamento quebrado sem aviso | Migrations revisadas à parte; testes de RLS desde o início (R1 §1, §3) | ISO-DB-01, ISO-DB-06 | T01 | Alta | previsto |

### 2.8. Bucket tratado e URLs assinadas

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| TRA-01 | URL emitida para foto de outro tenant ou não vinculada à ocorrência | Vazamento entre municípios | Rota valida vínculo, tenant, papel e aprovação da anonimização (R1 §3) | ISO-URL-01 a 03 | T06 | Crítica | previsto |
| TRA-02 | URL assinada repassada, registrada em log ou histórico do navegador | Acesso por quem não tem conta | Expira em 60 s; nunca em logs (R1 §3, §5). A URL é ao portador e a imagem baixada fica fora de controle | ISO-URL-04, ISO-URL-07, ISO-LOG-01 | T06/T07 | Média | parcial (L-14) |
| TRA-03 | Chave de objeto previsível ou com dado pessoal | Enumeração, vazamento por URL | Chaves aleatórias por tenant, sem nome ou coordenada (R1 §5) | ISO-STO-05, ISO-URL-05 | T03 | Média | previsto |
| TRA-04 | Tratado retido além de 30 dias ou 12 meses; versões antigas persistem | Retenção acima da política | Expiração com reconciliação; atenção a versionamento e preservação legal (R1 §5) | SEC-14 | T08 | Média | previsto |
| TRA-05 | Imagem tratada ainda mostra pessoas, casas, comércio | Dado pessoal residual tratado como público | R1 §5 manda proteger tratados como dados operacionais | — | T06/T08 | Média | previsto (ver §5) |

### 2.9. Painel e sessão humana

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| PAN-01 | Senha comprometida de servidor municipal | Acesso a evidências e ações em nome do usuário | MFA/AAL2 exigido no piloto; JWT com issuer, audience, exp e assinatura (R1 §5) | SEC-25 | T08 | Alta | previsto |
| PAN-02 | Servidor exonerado ou transferido mantém acesso; recuperação de MFA por canal fraco | Acesso indevido persistente | membership.active (R1 §3). Sem processo de desligamento, revogação de sessão nem recuperação de MFA | ISO-API-06 | T06/T08 | Alta | parcial (L-05) |
| PAN-03 | XSS ou token guardado de forma insegura no navegador; sem expiração por inatividade | Sequestro de sessão | Não definido (sem CSP, política de armazenamento de token ou tempo de sessão) | — | T07 | Alta | lacuna (L-05) |
| PAN-04 | Escalada de papel: reviewer age fora da secretaria, field_operator em ocorrência não atribuída | Alteração indevida | Papéis e autorização de objeto em toda rota (R1 §5) | ISO-API-10 | T06 | Alta | previsto |
| PAN-05 | Alteração direta de status ou repetição de evento | Fechamento falso de reparo | Só eventos com expected_version e request_id; sem PATCH genérico (R1 §3) | SEC-26 | T06 | Média | previsto |
| PAN-06 | Suporte técnico com acesso amplo | Acesso de terceiro aos dados do município | "Mínimo, auditado e temporário"; sem raw por padrão (R1 §5). Mecanismo não definido | — | T08 | Alta | parcial (L-11) |
| PAN-07 | Provedor de tiles recebe coordenadas e IP dos usuários | Compartilhamento com terceiro não listado | Tiles de provedor autorizado, cache conforme licença (R1 §5) | — | T07 | Baixa | parcial (ver §5) |

### 2.10. Exportação CSV

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| CSV-01 | Injeção de fórmula em campo de texto livre (reason) | Execução na planilha do gestor | Proteção contra fórmulas (R1 §3, T08) | SEC-27 | T08 | Média | previsto |
| CSV-02 | CSV com linhas de outro município ou com chaves de objeto | Vazamento | Papel gestor/auditor, filtros, auditoria; sem referência a raw (R1 §3; R1.1 §5) | ISO-EXP-01 a 05 | T08 | Crítica | previsto |
| CSV-03 | Extração em massa; arquivo circula por e-mail sem controle | Dados fora do sistema e da retenção | Auditoria da exportação (R1 §3). Sem limite de volume, lista fechada de colunas nem regra para o arquivo baixado | — | T08 | Média | parcial (L-15) |

### 2.11. Logs e observabilidade

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| LOG-01 | Token, URL assinada, JPEG, placa ou coordenada em log ou em ferramenta de terceiros | Vazamento por canal lateral | Lista do que nunca registrar; tenant pseudonimizado (R1 §5) | ISO-LOG-01, ISO-LOG-02 | T01/T08 | Alta | previsto |
| LOG-02 | Log de aplicação sem prazo, sem controle de acesso, hospedado fora do país | Retenção e transferência não avaliadas | Só o log de auditoria tem prazo (12 meses, R1 §5) | — | T08 | Média | lacuna (L-16) |
| LOG-03 | Leitura de evidência e geração de URL não auditadas | Sem resposta a "quem viu esta foto" | audit_events existe (R1 §3); o R1 não lista quais ações geram evento | SEC-24 | T06 | Alta | parcial (L-13) |
| LOG-04 | Pseudônimo de tenant reversível (hash simples do UUID) | Reidentificação do município no provedor de observabilidade | Não definido | — | T01 | Baixa | lacuna (L-16) |
| LOG-05 | Alerta de "vazamento" sem definição de sinal | Incidente não detectado | T08 lista o alerta, sem critério | — | T08 | Alta | lacuna (L-17) |

### 2.12. Backups

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| BKP-01 | Backup nunca testado não restaura | Perda de histórico e evidência | Backup diário, restauração testada em ambiente isolado (R1 §5, T08) | REST-01 (roteiro no plano de CI) | T08 | Alta | previsto |
| BKP-02 | Restauração traz de volta registros expirados ou apagados; referências para objetos já removidos | Dado excluído reaparece; inconsistência banco × storage | Reconciliação de referências e objetos (R1 §5). Sem passo pós-restauração definido | REST-01 passo 7 | T08 | Alta | parcial (L-03) |
| BKP-03 | Backup sem criptografia ou acessível com a mesma credencial de produção | Cópia integral de todos os municípios | Não definido | — | T08 | Alta | lacuna (L-07) |
| BKP-04 | Bucket tratado sem cópia; perda de evidência de até 12 meses | Perda de prova de antes e depois | Não definido (o R1 só exclui o raw do backup) | — | T08 | Média | lacuna (L-03) |
| BKP-05 | Restauração feita em staging ou dev com dados reais | Dados reais em ambiente menos protegido | Ambientes separados, fixtures sintéticas (R1 §5) | REST-01 passo 2 | T08 | Alta | previsto |

### 2.13. Cadeia de fornecimento (código e artefatos de IA)

| ID | Ameaça | Impacto | Controle previsto (fonte) | Teste | T | Sev. | Status |
|---|---|---|---|---|---|---|---|
| SUP-01 | Peso de terceiro (checkpoint PyTorch ou TorchScript) executa código ao ser carregado | Comprometimento do worker que lê originais | Tratar como artefato potencialmente executável; ambiente isolado, dependências fixadas, formato de inferência verificado, hash, estrutura e limites de recursos (R1.1 §3.1) | SEC-28 | T04 | Crítica | previsto |
| SUP-02 | Execução de scripts, notebooks ou ambientes dos repositórios de referência | Código arbitrário na máquina de desenvolvimento | Proibição expressa (R1.1 §3.1; handoff A3) | revisão (checklist do integrador) | T04 | Alta | previsto |
| SUP-03 | Peso trocado na origem ou no nosso armazenamento | Modelo adulterado em produção | Revisão fixa, pesos por hash externo, artifact_digest (R1 §3, §6; R1.1 §3). Sem definição de onde ficam os pesos nem quem aprova | SEC-29 | T04 | Alta | parcial (L-23) |
| SUP-04 | Licença incompatível (família Ultralytics, RDD2022 com licenças divergentes, checkpoints de origem externa) | Obrigação de abrir código ou uso não permitido | Verificação antes do uso; alternativa licenciada; license_ref (R1 §4; R1.1 §3, §3.1) | revisão (checklist do integrador) | T04 | Alta | previsto (ver §5) |
| SUP-05 | Dependência vulnerável ou maliciosa (pip, npm, Gradle, imagem base) | Comprometimento da aplicação | Lockfiles, auditoria de dependências, SBOM, varredura de segredos no CI; corrigir críticas e altas antes do piloto (R1 §5, T01) | etapas do CI | T01 | Alta | previsto |
| SUP-06 | Segredo publicado no repositório ou vazado do ambiente de produção | Acesso direto a banco e storage | .gitignore, .env fora do git, varredura de segredos, credenciais separadas por ambiente (R1 §6, T01, T08). Sem cofre nem rotação definidos | etapa de segredos do CI | T01/T08 | Crítica | parcial (L-24) |
| SUP-07 | Fotos de rua, dataset ou pesos entram no git | Publicação indevida de dado pessoal | Proibição no R1 §6 e no handoff | etapa de CI "arquivos proibidos" | T01 | Alta | previsto |

### 2.14. Testes de segurança referenciados (a especificar na tarefa indicada)

| ID | O que comprova | T |
|---|---|---|
| SEC-01 | Arquivo do spool não é legível fora do app em aparelho de teste; depende da decisão de L-08 | T02 |
| SEC-02 | APK de release não contém segredo de servidor (varredura do artefato) | T02 |
| SEC-03 | App recusa certificado inválido; nenhum tráfego em texto claro | T02 |
| SEC-04 | Sem turno iniciado não há captura; áudio nunca é solicitado | T02 |
| SEC-05 | Spool no teto pausa a captura e alerta; nenhum item em fila é apagado | T02 |
| SEC-06 | Código de cadastro reutilizado, vencido ou de outro tenant é recusado; tentativas repetidas recebem 429 | T03 |
| SEC-07 | Dispositivo revogado recebe 401 em token, turno e foto | T03 |
| SEC-08 | Foto com relógio ou posição fora da tolerância é recusada com 422 | T03 |
| SEC-09 | Tabela devices não guarda segredo recuperável | T01 |
| SEC-10 | Arquivo acima de 5 MiB, acima de 12 MP, não JPEG ou truncado recebe 413 ou 422 sem estourar memória | T03 |
| SEC-11 | Nome de arquivo ou campo com `../` não altera a chave do objeto | T03 |
| SEC-12 | Mesmo ID e digest gera uma foto e um job; digest divergente recebe 409 | T03 |
| SEC-13 | Acima do limite configurado a API responde 429 e o serviço segue disponível | T03 |
| SEC-14 | Objeto vencido é removido, inclusive versões antigas; referência no banco é marcada | T03/T08 |
| SEC-15 | Configuração do bucket: privado, sem ACL pública, criptografia em repouso se L-07 for aceita | T08 |
| SEC-16 | Auditoria manual de 500 imagens tratadas, com composição da amostra registrada | T04 |
| SEC-17 | Com um detector de privacidade indisponível, a foto vai a privacy_failed e não há detecção nem URL | T04 |
| SEC-18 | JPEG tratado não contém EXIF, GPS nem miniatura; região mascarada não preserva pixels originais | T04 |
| SEC-19 | Worker de anonimização não alcança a internet e só tem as permissões de storage necessárias; depende de L-12 | T08 |
| SEC-20 | Versão de política de privacidade não aprovada bloqueia a publicação | T04 |
| SEC-21 | Detector nunca é agendado para foto que não esteja em sanitized | T04 |
| SEC-22 | Saída com NaN, classe desconhecida ou caixa inválida é rejeitada e o job falha com código | T04 |
| SEC-23 | Rollback para o modelo anterior por digest; detecções antigas inalteradas | T08 |
| SEC-24 | UPDATE e DELETE em occurrence_events e audit_events são negados ao papel da API; ações sensíveis geram evento | T06 |
| SEC-25 | Sessão sem AAL2 é recusada nas rotas humanas; JWT vencido, de outro issuer ou audience recebe 401 | T08 |
| SEC-26 | Evento com expected_version antiga recebe 409; request_id repetido devolve o evento existente | T06 |
| SEC-27 | Células iniciadas por `=`, `+`, `-`, `@`, tabulação ou retorno de carro saem neutralizadas no CSV | T08 |
| SEC-28 | Carga de peso ocorre em ambiente sem rede e sem credenciais; formato e hash conferidos antes da carga | T04 |
| SEC-29 | Worker recusa iniciar com artefato cujo digest difere de model_versions.artifact_digest | T04 |

## 3. Lacunas: ameaças sem controle definido no R1/R1.1

Ordenadas pela gravidade proposta. Cada uma pede decisão do integrador (ADR) antes da tarefa indicada.

| ID | Lacuna | Por que importa | Decidir antes de | Sev. |
|---|---|---|---|---|
| L-01 | **Como o RLS é aplicado na prática.** O R1 exige RLS e "papéis restritos", mas não diz como a API fixa o tenant por transação, como evita vazamento pelo pool de conexões, nem com que papel o worker lê a fila de todos os tenants (claim_job não recebe tenant). | É o controle central do isolamento. Se o worker ou a API usarem um papel que ignora RLS, os testes de "duas cidades" passam na API e falham no banco. | T01 | Crítica |
| L-02 | **Tabelas globais e usuário em mais de um município.** municipalities e model_versions não têm tenant_id; não há política de leitura. Não há regra para escolher o tenant ativo de quem tem dois vínculos. | Lista de clientes visível; ação gravada no município errado. | T01 | Alta |
| L-03 | **Backup × retenção × exclusão.** Backups de 7–30 dias guardam o que a política já mandou apagar. Não há passo pós-restauração, nem decisão sobre backup do bucket tratado, RPO e RTO. | Restaurar pode reintroduzir dado excluído ou apontar para objetos inexistentes. | T08 (decisão em T01) | Alta |
| L-04 | **Conflito entre o prazo de 24 h e o processamento.** Se o worker parar por mais de 24 h, ou a foto cair em privacy_failed, o R1 não diz se o original é apagado (perde-se a evidência) ou mantido (estoura a política). O R1.1 fala em "quarentena e revisão" sem dizer quem pode ver o original. | Decisão de privacidade que não pode ser tomada pelo código em silêncio. | T03/T04 | Alta |
| L-05 | **Sessão e ciclo de vida de contas humanas.** Sem definição de duração e revogação de sessão, armazenamento do token no navegador, CSP, recuperação de MFA, desligamento de servidor exonerado e bloqueio por tentativas. | Conta de servidor público é o caminho mais provável de acesso indevido. | T06/T07 | Alta |
| L-06 | **Motorista como titular.** Turnos, trajetos, velocidade e horários ficam ligados a dispositivo e veículo e aparecem em /v1/coverage. Não há minimização (por exemplo, quem vê velocidade) nem regra de acesso. | Risco de uso para controle de jornada, fora da finalidade declarada. | T01 (campos) e T06 (acesso) | Alta |
| L-07 | **Criptografia em repouso e chaves.** O R1 cita TLS e spool criptografado "conforme avaliação", mas não trata criptografia de buckets, banco e backups, nem quem guarda as chaves. | Acesso à infraestrutura do provedor ou a um backup expõe todos os municípios. | T08 | Alta |
| L-08 | **Spool do aparelho.** A criptografia está "conforme avaliação"; não há decisão, nem limpeza remota, nem prazo máximo de permanência da foto original no aparelho. | O aparelho fica em veículo de frota e é o ponto fisicamente mais exposto. | T02 | Alta |
| L-09 | **Distribuição e assinatura do APK.** Sem canal de instalação, custódia da chave de assinatura nem controle de versão mínima aceita pela API. | APK adulterado captura fora das regras. | T02 | Alta |
| L-10 | **Autenticidade da captura.** Sem atestação do aparelho ou detecção de localização simulada. | Dispositivo legítimo pode gerar ocorrências falsas; a revisão humana atenua, não impede. | T03 (aceitar risco ou tratar) | Média |
| L-11 | **Acesso excepcional** (suporte e "acesso de incidente" ao raw): sem quem autoriza, por quanto tempo, como se registra e como se encerra. | É o único caminho humano previsto até o original. | T08 | Alta |
| L-12 | **Isolamento de execução dos workers.** Sem restrição de rede de saída, sem regra para arquivos temporários e dumps, sem separação entre o processo que lê raw e o que carrega pesos de terceiros (o R1 §2 prevê um único processo worker). | O mesmo processo teria acesso aos originais e carregaria artefatos de terceiros (SUP-01). | T04 | Alta |
| L-13 | **Escopo e imutabilidade da auditoria.** O R1 não lista quais ações geram audit_events (leitura de evidência, emissão de URL, exportação, login, mudança de papel, acesso de suporte) nem declara a tabela append-only. | Sem isso não se responde "quem viu o quê" num incidente. | T01/T06 | Alta |
| L-14 | **Evidência fora do sistema.** URL assinada é ao portador por 60 s; imagem baixada, captura de tela e CSV saem do controle. Sem marca d'água, cabeçalhos de cache ou termo de uso definidos. | Risco residual a aceitar por escrito ou a reduzir. | T06/T07 | Média |
| L-15 | **Limites da exportação.** Sem lista fechada de colunas, teto de linhas e frequência. | Extração em massa por conta legítima. | T08 | Média |
| L-16 | **Logs de aplicação.** Sem prazo de retenção, controle de acesso, local de hospedagem nem método de pseudonimização do tenant. | Log é cópia paralela de dados operacionais. | T01/T08 | Média |
| L-17 | **Detecção de incidente.** T08 cita alerta de "vazamento" sem dizer qual sinal o dispara (por exemplo, pico de 404 entre tenants, volume de URLs, exportações). | Sem detecção, o checklist do §6 nunca começa. | T08 | Alta |
| L-18 | **Fixação de certificado no app** não é mencionada. | Atenua interceptação com autoridade certificadora indevida no aparelho; tem custo operacional. Decidir e registrar. | T02 | Baixa |
| L-19 | **Prazo da fila offline** fica "a definir" no R1 §5. | Sem número não há teste nem linha de retenção completa. | T02 | Média |
| L-20 | **Algoritmo do key_hash e rotação da credencial do dispositivo.** | Define o dano de um vazamento do banco. | T01 | Média |
| L-21 | **Cota por dispositivo e por tenant** (fotos por dia, bytes). | Rate limit por requisição não limita custo acumulado. | T03 | Média |
| L-22 | **Critério para ocultação opaca em vez de borrão.** | Borrão fraco pode ser revertido; a escolha muda a utilidade para o detector. | T04 | Média |
| L-23 | **Custódia e aprovação de modelos.** Onde ficam os pesos aprovados, quem aprova (approved_at não tem aprovador) e com que controle de acesso; idem para o dataset de treino tratado. | Peso adulterado ou dataset copiado sem rastro. | T04 | Alta |
| L-24 | **Gestão de segredos em produção.** Sem cofre, rotação nem procedimento para segredo vazado. | A varredura no CI detecta, não remedia. | T08 | Alta |
| L-25 | **Atendimento a titulares e fim de contrato.** Sem meio técnico para localizar imagens por local e horário a pedido de um titular, nem procedimento de devolução e eliminação ao encerrar um município. | O R1 §5 remete ao contrato; a capacidade técnica precisa existir antes. | T06/T08 | Alta |
| L-26 | **Treino com dados de vários municípios.** O dataset "tratado e autorizado" (R1 §2) sai do isolamento por tenant; o modelo treinado com a cidade A atende a cidade B. | Questão de propriedade e finalidade (ver §5) com efeito técnico em manifestos. | T04 | Média |

## 4. Retenção — proposta a confirmar com o controlador

Números reproduzidos do R1 §5 sem alteração. Nenhum prazo está implementado nem aprovado.

| Dado | Prazo proposto no R1 §5 | Observação do A6 |
|---|---|---|
| Original (raw) no servidor | Excluído após a anonimização; retenção máxima de 24 h | Ver L-04 |
| Fila offline no aparelho | "Prazo e limite operacionais definidos" (sem número) | R1 §4 propõe teto inicial de 8 GB de spool, a confirmar no aparelho. Ver L-19 |
| Tratados descartáveis sem ocorrência | 30 dias | — |
| Evidência de ocorrência | Até 12 meses ou obrigação contratual | — |
| Logs de auditoria | 12 meses | — |
| Backups | 7–30 dias | Ver L-03 |
| Bucket raw em backup | Sem backup normal | — |

Regras que acompanham a tabela no R1 §5: expirar referências e objetos com reconciliação; não aplicar a política a cegas se houver preservação legal; atentar para objetos versionados e backups.

Sem prazo no R1 (a perguntar ao controlador): metadados de fotos e GPS após a exclusão da imagem; detecções; ocorrências e seus eventos; turnos e trajetos; logs de aplicação; dataset de treino; arquivos CSV exportados; contas e vínculos inativos; relatórios de calibração.

## 5. Itens que dependem de parecer jurídico ou do encarregado de dados

O A6 não é advogado. São perguntas; nenhuma resposta é presumida e nenhum item abaixo deve ser lido como afirmação de conformidade. Origem: R1 §5 (bases legais, conflito de interesse, avaliação de impacto, transferências internacionais), R1.1 §3 e §3.1 (licenças).

**Papéis e bases legais**
1. Em cada arranjo de contratação, quem é controlador e quem é operador? Há controladoria conjunta em alguma finalidade (por exemplo, treino de modelo)?
2. Qual base legal sustenta a captura de imagens de vias públicas por veículos de frota, para cada finalidade: zeladoria, auditoria, treino de modelo, relatórios?
3. A imagem do entorno pode conter dado sensível ou de crianças e adolescentes? O que isso muda?
4. Qual base legal e qual transparência se aplicam ao motorista e à equipe de campo (trajeto, horário, velocidade)? Há exigência trabalhista ou de acordo coletivo? (L-06)
5. O uso de imagens tratadas de um município para treinar modelo que atende outro é compatível com a finalidade e com a propriedade definida em contrato? (L-26)

**Relatório de impacto e transparência**
6. É exigido relatório de impacto à proteção de dados antes da prova técnica, antes do piloto, ou em ambos? Quem elabora e quem aprova?
7. Que aviso ao público é necessário (no veículo, no site da prefeitura)? Qual o canal dos titulares e quem responde?
8. Como atender pedido de acesso ou eliminação de quem diz ter sido fotografado, sem identificar a pessoa na imagem? (L-25)

**Retenção**
9. Os prazos do §4 são aceitáveis? Há norma de arquivo público, de controle externo ou contratual que imponha prazo maior, ou preservação legal?
10. Cópias em backup por 7–30 dias após a exclusão são aceitáveis? (L-03)

**Conflito de interesse**
11. O R1 §5 manda consultar sobre conflito de interesse sem dizer qual. Qual é o conflito a avaliar (por exemplo, atuação da mesma empresa em fiscalização pública, marketing político e fornecimento a prefeituras)? Há impedimento de contratação ou dever de segregação de dados entre frentes?
12. Quem pode ser encarregado sem conflito com as funções técnicas e comerciais?

**Transferência internacional e suboperadores**
13. Quais fornecedores tratam dados fora do Brasil (autenticação, banco, storage, observabilidade, e-mail ou SMS de MFA, tiles de mapa, GPU)? O R1 §5 só prevê banco em São Paulo "se disponível".
14. Qual mecanismo de transferência se aplica a cada um e o que o contrato com o município precisa autorizar?
15. O provedor de tiles recebe coordenadas consultadas e IP dos usuários: isso é tratamento por suboperador?

**Incidentes**
16. Quem decide se um incidente "pode acarretar risco ou dano relevante" e em quanto tempo? Como o prazo do operador para avisar o controlador entra no contrato?
17. Há prazo de comunicação em legislação específica aplicável ao município contratante?

**Licenças e propriedade intelectual**
18. A família Ultralytics (AGPL-3.0 ou licença Enterprise) pode ser usada no produto privado? Em que forma de distribuição? (R1.1 §3.1)
19. Qual licença vale para o RDD2022, dada a divergência entre o README e o registro Figshare? (R1.1 §3)
20. Os termos efetivos dos pesos do EgoBlur e dos dois modelos do Hugging Face permitem uso comercial?

**Produto**
21. O contrato precisa vedar o uso das evidências para multa ou sanção, já que o R1 exclui fiscalização automatizada?

## 6. Checklist de resposta a incidente (rascunho para T08)

Base: R1 §5 (bloquear acesso, registrar escopo, preservar evidências permitidas, comunicar o controlador imediatamente, seguir as obrigações de comunicação). É rascunho de procedimento; nunca foi exercitado.

**Detecção e triagem**
- [ ] Registrar data e hora da ciência, quem detectou e por qual sinal (depende de L-17).
- [ ] Classificar: acesso entre municípios; exposição de original; exposição de tratado; credencial ou segredo vazado; aparelho perdido; perda de dados; artefato de IA comprometido.
- [ ] Abrir registro do incidente com identificador próprio; não copiar imagens nem dados pessoais para o registro.

**Contenção**
- [ ] Revogar o que foi comprometido: dispositivo (revoked_at), sessão ou vínculo do usuário, credencial de serviço, segredo.
- [ ] Suspender a emissão de URLs assinadas e a exportação CSV do tenant afetado, se o vetor passar por elas.
- [ ] Parar o worker se o vetor for anonimização ou modelo; fotos ficam em fila, sem publicação.
- [ ] Voltar ao modelo anterior por digest, se o artefato for o problema.

**Escopo e evidência**
- [ ] Levantar por request_id, audit_events e logs: quais tenants, quais objetos, quantos titulares possíveis, por quanto tempo.
- [ ] Preservar logs e eventos do período antes que a retenção os apague; registrar a suspensão da expiração.
- [ ] Acesso ao raw para investigação só pelo procedimento excepcional (L-11), com registro.

**Comunicação**
- [ ] Avisar o controlador (município) imediatamente, com o que se sabe e o que não se sabe.
- [ ] O controlador, com o encarregado e o jurídico, decide se há risco ou dano relevante e se comunica à ANPD e aos titulares. A plataforma fornece as informações; não decide sozinha.
- [ ] Observar o prazo da tabela abaixo e eventual prazo de legislação específica.
- [ ] Guardar o registro do incidente (prazo de guarda: não verificado nesta sessão).

**Recuperação e aprendizado**
- [ ] Corrigir a causa, acrescentar teste que reproduza a falha e rodar o catálogo ISO completo antes de reabrir.
- [ ] Revisar esta matriz e a lista de lacunas.

### Prazo de comunicação à ANPD — verificação da fonte

| Item | Registro |
|---|---|
| URL | https://www.gov.br/anpd/pt-br/anpd/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis (a mesma citada no R1 §5 e §11) |
| Data da consulta | 2026-12-22, por WebFetch. A ferramenta devolveu **cópia armazenada obtida em 2026-12-17 21:19 UTC**; a página informa última modificação em 28/11/2026 |
| Status | **Verificado na fonte**, com a ressalva de ser cópia de cinco dias antes |

O que a página informa, segundo a consulta (resumo do A6):
- A comunicação à ANPD e aos titulares cabe ao controlador, "no prazo de três (3) dias úteis", salvo prazo previsto em legislação específica. Coincide com o que o R1 §5 registra.
- A página remete aos arts. 6º e 9º da Resolução CD/ANPD nº 15, de 24 de abril de 2024 (Regulamento de Comunicação de Incidente de Segurança).
- Comunica-se o incidente confirmado, que envolva dados pessoais e possa acarretar risco ou dano relevante aos titulares.
- O operador informa o controlador sem demora injustificada; a página não dá prazo em dias para o operador.
- É possível comunicação preliminar seguida de complementar, justificada, em até vinte dias úteis contados da comunicação.
- O envio é por peticionamento eletrônico no sistema SEI da ANPD.

**Não verificado nesta sessão:**
- O marco inicial da contagem dos três dias úteis (a página consultada não o informa).
- O texto integral da Resolução CD/ANPD nº 15/2024 (não foi aberto).
- Prazo diferenciado para agentes de pequeno porte (a página consultada não menciona).
- Dever e prazo de guarda do registro de incidentes (a página consultada não menciona).
- Existência de legislação específica com outro prazo aplicável ao caso.
- A versão da página no próprio dia 2026-12-22.
