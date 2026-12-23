# Lupa do Asfalto — wireframes, mocks e matriz de permissões do painel

- **Tarefa:** T00 (preparação de T07)
- **Agente:** A5 — UI/UX
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22, segunda revisão
- **Contrato usado:** `docs/protocols/openapi.yaml`, versão 1.0.0-proposta.2 (commit base 03c2801)

Especificação apenas: nenhum código de produto. Em conflito, vale o [ADR-0002](../../adr/ADR-0002-decisoes-de-contrato-para-t01.md), com as seções finais acima das primeiras; depois o YAML do A2; depois o R1. "ADR" e "A2" abaixo citam esses documentos, "[P]" marca proposta ainda não decidida e "a decidir" marca o que nenhum deles define. O painel mostra sugestões e evidências; toda mudança de estado é ação de uma pessoa. A interface nunca recebe nem exibe a foto original, só a tratada.

**Defeitos da revisão cruzada:** A5-1, mocks refeitos a partir do contrato e validados (§6); A5-2, prioridade recalculada pela regra do A4 (§6.2); A5-3, mensagens ligadas a `privacy_pending` e `privacy_failed` (§3.1); A5-4, normas citadas com fonte e data (§8); A5-5, `client_request_id` para idempotência e `request_id` só para correlação (§3.2); A5-6, forma do primeiro fator marcada "a decidir" (§1).

## 1. Inventário de telas do MVP
| # | Tela | Quem usa | O que faz | Rotas (`GET /v1/me` e `GET /v1/departments` em todas) |
|---|---|---|---|---|
| 1 | Acesso | Todos | Entrar com segundo fator (Supabase Auth, AAL2, R1 §5). Primeiro fator, com ou sem senha: **a decidir** | Provedor de identidade |
| 2 | Mapa | Todos, no seu escopo | Ver ocorrências; filtrar por secretaria e por uma situação; abrir ficha | `GET /v1/occurrences` com `bbox`, `status`, `department`, `cursor` |
| 3 | Revisão: candidatas | admin, reviewer; auditor lê | Confirmar com gravidade, descartar, corrigir ponto, pular (não grava) | `GET /v1/occurrences` com `status=candidate`; `POST /v1/occurrences/{id}/events` |
| 4 | Revisão: pendências | admin, reviewer; auditor lê | Decidir associação, reabertura e verificação de reparo (§2.3) | `GET /v1/reviews` com `state`, `kind`; `POST /v1/reviews/{id}/resolve`; `POST /v1/occurrences/{id}/events` |
| 5 | Ficha | Todos, no seu escopo | Evidência, prioridade explicada, histórico e ações permitidas (§4) | `GET /v1/occurrences/{id}`; `GET /v1/occurrences/{id}/evidence/{photo_id}`; `POST /v1/occurrences/{id}/events` |
| 6 | Lista do dia | Todos, no seu escopo | O que atender hoje, em ordem explicável | `GET /v1/day-list` com `department` |
| 7 | Campo (celular) | field_operator | Iniciar atendimento e informar reparo, por texto | As de 5 e 6 |
| 8 | Cobertura | admin, reviewer, auditor | Turnos, pontos de captura e descartes por motivo | `GET /v1/coverage` com `from`, `to` |
| 9 | Dispositivos | admin | Emitir código de cadastro, ver e revogar aparelhos | `GET /v1/devices`; `POST /v1/devices/enrollment-codes`; `POST /v1/devices/{id}/revoke` |
| 10 | Exportação CSV | admin, auditor | Baixar ocorrências filtradas | `GET /v1/exports/occurrences.csv` com `status`, `department`, `from`, `to` |

Fora do MVP (R1 §1): alertas em tempo real, assistente de IA, integração 156, roteirização, iOS. **Sem tela nesta versão:** unir e separar (existem no contrato; P7), envio de foto pela equipe (ADR D-21), gestão de usuários (nenhuma rota).

## 2. Wireframes
Convenções: `[ ]` botão, `( )` filtro ou opção, `…` no botão abre formulário, `◉` ponto, `○` círculo de margem. Os dados são os do §6 (SINTÉTICO), com horários em `America/Sao_Paulo`, que vem de `municipality.timezone`. Listas e mapa não carregam fotos: a foto tratada só é pedida ao abrir a ficha ou o item. Botões que o papel ou a situação não permitem não aparecem.

### 2.1 Mapa com ficha lateral — 1440 px (municipal_admin)
```
+--------------------------------------------------------------------------------------------------------+
| Lupa do Asfalto · Município Sintético A   Mapa | Revisão | Lista do dia | Cobertura | Dispositivos   ▾ |
+--------------------------------------------------------------------------------------------------------+
| Secretaria (Todas ▾)  Situação (Todas ▾)  [Limpar filtros]                             [Exportar CSV]  |
+-------------------------------------------------------------+------------------------------------------+
|      ◉            ◉        ___                              | Buraco · A revisar            [Fechar ×] |
|                           / ◉ \  <- selecionado, ±4,3 m     | [         foto tratada (16:9)          ] |
|   ◉                       \___/        ◉                    | Ponto estimado · margem de ±4,3 m        |
| +-- Legenda -----------------+                              | Confira no local.                        |
| | ● Buraco   ■ Entulho       |                              | Secretaria: sem secretaria               |
| | rótulo e forma = situação  |                              | Prioridade 40 · gravidade não informada  |
| | ○ margem do ponto          |                              | Vista em 1 turno · última 19/12 09:00    |
| +----------------------------+                              | [Confirmar…] [Descartar…]                |
| Mostrando 200. Aproxime o mapa para ver as demais.          | [Corrigir ponto…] [Abrir ficha completa] |
+-------------------------------------------------------------+------------------------------------------+
```

"Vista em N turnos" vem do fator de reincidência (1, 2, "3 ou mais"), porque a lista não traz contagem. Sem `uncertainty_m`, não há círculo. No celular não há exportação.

### 2.2 Revisão: candidatas — 1440 px
```
+--------------------------------------------------------------------------------------------------------+
| Revisão   [Candidatas]  Pendências                           Secretaria (Todas ▾)    12 carregadas     |
+-------------------------------------------------------------+------------------------------------------+
| +-------------------------------------------------------+   | Sugestão do sistema: Buraco              |
| |         foto tratada, com a área marcada              |   | Pontuação do detector: 0,74 (de 0 a 1)   |
| +-------------------------------------------------------+   | A decisão é sua. O sistema só sugere.    |
| Passagens: [19/12 09:00]                                    | Ponto estimado · margem de ±4,3 m        |
| +-------------------- mini mapa ------------------------+   | Gravidade (obrigatória ao confirmar)     |
| |                        ( ◉ )                          |   |  ( ) Baixa   ( ) Média   ( ) Alta        |
| +-------------------------------------------------------+   |  Não dá para mudar depois nesta versão.  |
|                                                             | Secretaria (opcional) (Obras ▾)          |
|                                                             | Motivo (obrigatório) [________________]  |
| [Pular]  [Abrir ficha]                                      | [Confirmar] [Descartar] [Corrigir ponto] |
+-------------------------------------------------------------+------------------------------------------+
```

- **Gravidade é obrigatória ao confirmar** (0, 0,5 ou 1; ADR D-05 e §9). Nenhuma opção vem marcada. Sem escolha, a interface não envia e mostra "Escolha a gravidade para confirmar". A gravidade é visual, não é medida de profundidade.
- **O motivo é obrigatório nas 11 ações**, de 1 a 500 caracteres. A interface não preenche motivo pela pessoa.
- Descartar avisa: "Uma ocorrência descartada não volta. Se o problema reaparecer aqui, ele virá como pendência."
- O contrato não devolve total: o texto diz "carregadas", nunca "restantes".

### 2.3 Revisão: pendências — 1440 px
```
+--------------------------------------------------------------------------------------------------------+
| Revisão   Candidatas  [Pendências]            Tipo (Todos ▾: associação, reabertura, verificação)      |
+-------------------------------------------------------------+------------------------------------------+
| Da mais antiga para a mais nova                             | Verificação · Reparo contestado          |
|                                                             | A foto de 20/12 07:00 ainda mostra um    |
|   Verificação   18/12  Nova passagem sem o problema         | buraco a 1,1 m do ponto reparado.        |
| > Verificação   20/12  Reparo contestado                    | +----- ANTES ------+----- DEPOIS ------+ |
|   Associação    21/12  Mais de uma ocorrência próxima       | |   foto tratada   |   foto tratada    | |
|   Reabertura    21/12  O problema pode ter voltado          | +------------------+-------------------+ |
|                        2 detecções                          | Ocorrência …0009 · Reparo informado      |
|                                                             | Motivo (obrigatório) [________________]  |
|                                                             | [Pedir retorno da equipe]                |
| [Carregar mais]                                             | [A detecção está errada]  [Abrir ficha]  |
+-------------------------------------------------------------+------------------------------------------+
```

| Pendência | Texto principal | Botões e chamada |
|---|---|---|
| `associacao` | "Esta detecção pode ser de uma ocorrência que já existe." | [É o mesmo problema] → `resolve` com `vincular` e `occurrence_id`; [É outro problema] → `criar_ocorrencia`; [Não é um problema] → `descartar` |
| `reabertura` | "O problema pode ter voltado depois do encerramento." | [Reabrir] → evento `reabrir` com `evidence_photo_id` da detecção; [É outro problema] → `criar_ocorrencia`; [Não é um problema] → `descartar` |
| `verificacao`, sem detecção | "Nova passagem sem o problema na imagem. Compare as fotos." | [Conferir reparo e encerrar] → evento `verificar` com `evidence_photo_id`; [Pedir retorno da equipe] → evento `pedir_retorno`; [A foto não serve] → `descartar` |
| `verificacao`, com `detection_count > 0`: **reparo contestado** (ADR F-11; A2 D-17) | "O problema ainda aparece depois do reparo informado." | [Pedir retorno da equipe] → evento `pedir_retorno`; [A detecção está errada] → `descartar`, que mantém `repair_reported` |

- Em `reabertura`, `vincular` não aparece: com foto posterior ao encerramento a API responde 422. Em `verificacao`, `resolve` só aceita `descartar`.
- A decisão vale para todas as detecções da pendência. A tela mostra todas e envia o número visto em `expected_detection_count`.
- Os eventos exigem `expected_version`, que a pendência não traz. A tela lê `GET /v1/occurrences/{id}` de cada candidata antes de habilitar os botões; essa leitura também dá tipo, ponto e foto anterior.
- As fotos usam a rota de evidência de qualquer candidata. Candidata `rejected` aparece como "Descartada antes", e vincular a ela não a reativa.
- Motivos: `qualidade_insuficiente` → "Localização pouco precisa"; `proxima_de_rejeitada` → "Perto de uma descartada"; `candidatas_multiplas` → "Mais de uma ocorrência próxima"; `mesma_foto` → "Mais de um problema na mesma foto"; `direcao_divergente` → "Vista em outra direção"; `corredor_divergente` → "Vista de outra faixa ou via"; `possivel_deslocamento` → "O entulho pode ter mudado de lugar"; `reparo_contestado` → "Reparo contestado"; `possivel_reabertura` → "O problema pode ter voltado"; `passagem_sem_deteccao` → "Nova passagem sem o problema".

### 2.4 Ficha da ocorrência — 1440 px
```
+--------------------------------------------------------------------------------------------------------+
| ← Voltar    Ocorrência 3f1c…0005 · Buraco · Reparo informado                              versão 7     |
+-------------------------------------------------------------+------------------------------------------+
| ANTES (08/12/2026 07:00)     DEPOIS (18/12/2026 07:00)      | Ponto estimado · margem de ±5,2 m        |
| +-------------------------+  +-------------------------+    | +------------- mini mapa --------------+ |
| |      foto tratada       |  |      foto tratada       |    | |                ( ◉ )                 | |
| +-------------------------+  +-------------------------+    | +--------------------------------------+ |
| Nova passagem sem o problema na imagem. Isso não fecha a    | [Corrigir ponto…]                        |
| ocorrência: compare as fotos e decida.                      | Secretaria: Obras · Resp.: usuário …0002 |
| Passagens (2)   [01/12] [08/12]                             | Prioridade 69 · regra v1 [Por que 69?]   |
| Histórico (mais recente primeiro)                           |  gravidade alta: 35 · idade 15 dias: 10  |
|  v7 18/12 07:05 Nova passagem sem o problema: sistema       |  2 turnos: 6,7 · via: sem dado, 10       |
|  v6 16/12 07:00 Reparo informado: usuário …0002             |  equipamento público: sem dado, 7,5      |
|  v5 15/12 08:00 Atendimento iniciado: usuário …0002         | Idade parada desde o reparo informado.   |
|  v4 10/12 06:00 Atribuída: usuário …0001                    |                                          |
|  v3 09/12 13:00 Confirmada: usuário …0001                   | Motivo (obrigatório) [________________]  |
|  v2 08/12 07:00 Nova passagem ligada: sistema               | [Conferir reparo e encerrar]             |
|  v1 01/12 07:00 Candidata criada: sistema                   | [Pedir retorno da equipe]                |
+-------------------------------------------------------------+------------------------------------------+
```

"Antes" é a última observação anterior ao reparo informado; "Depois" é a foto da pendência ou de `after.evidence_photo_id` no histórico. Sem passagem posterior: "Ainda não há foto depois do reparo. Ela vem da próxima passagem do veículo.", e [Conferir reparo e encerrar] não aparece. A API não devolve nomes (L15); quando o autor é a própria pessoa, a tela diz "você".

### 2.5 Lista do dia — 1440 px
```
+-----+---------+--------------+----------------------------------+---------------+------------------------+
| Pri | Tipo    | Situação     | Local                            | Responsável   | Por que está aqui      |
+-----+---------+--------------+----------------------------------+---------------+------------------------+
| 65  | Buraco  | Atribuída    | -23,5511 / -46,6340 (±4,3 m)     | usuário …0002 | gravidade alta, 9 dias |
| 63  | Buraco  | Reaberta     | -23,5475 / -46,6300 (±4,6 m)     | usuário …0002 | gravidade alta, 3 turn.|
| 51  | Buraco  | Em atendim.  | -23,5520 / -46,6352 (corrigido)  | usuário …0002 | média, 14 dias         |
| 43  | Entulho | Confirmada   | -23,5498 / -46,6320 (do veículo) | —             | média, 7 dias          |
+-----+---------+--------------+----------------------------------+---------------+------------------------+
```

A coluna "Por que está aqui" é montada pela interface a partir de `priority_factors`. No celular cada linha vira um cartão com os mesmos dados. Para field_operator, a lista traz só as atribuídas; a ficha tem [Iniciar atendimento] (em Atribuída) e [Informar reparo] (em Atribuída ou Em atendimento). **Não há botão de anexar foto** (ADR D-21). Não há traçado de rota.

### 2.6 Dispositivos — 1440 px (só municipal_admin)
```
+--------------------------------------------------------------------------------------------------------+
| Dispositivos                                                            [Emitir código de cadastro]    |
+--------------------------------------------------------------------------------------------------------+
| Identificador       Perfil de câmera   Cadastrado em   Último contato     Situação                     |
| dev-sintetico-01    front-fixed-v1     01/12/2026      22/12 08:50        Ativo           [Revogar…]   |
| dev-sintetico-02    front-fixed-v1     01/12/2026      09/12 15:00        Revogado em 10/12            |
| dev-sintetico-03    front-fixed-v1     22/12/2026      Nunca              Ativo           [Revogar…]   |
+--------------------------------------------------------------------------------------------------------+
| Código de cadastro: SINTETICO-0000-0000   [Copiar]     Vale até 22/12/2026 09:15. Serve uma única vez. |
| Este código não será mostrado de novo. Se perder, emita outro.                             [Fechar]    |
+--------------------------------------------------------------------------------------------------------+
| Revogar dev-sintetico-01? Ele para de capturar e enviar no próximo contato. Não dá para desfazer.      |
| Para voltar a usar, faça novo cadastro.  Motivo (obrigatório) [____________] [Cancelar] [Revogar]      |
+--------------------------------------------------------------------------------------------------------+
```

O código fica só na memória da tela: não vai para endereço, armazenamento do navegador nem log, e some ao fechar ou vencer. A validade exibida é a de `expires_at` (15 minutos, [P] do A2). Em 390 px, cada aparelho vira um cartão com as mesmas ações. A lista não mostra veículo nem motorista.

### 2.7 Celular — 390 px: mapa, candidata e associação; ficha e campo
```
+--------------------------------------+  +--------------------------------------+  +--------------------------------------+
| ☰  Mapa · Município A             ▾  |  | ← Revisão · Candidatas               |  | ← Pendência · Associação             |
| [Filtros (2)]            [Legenda]   |  +--------------------------------------+  +--------------------------------------+
+--------------------------------------+  |    foto tratada (área marcada)       |  |    foto tratada (área marcada)       |
|        ◉        ___                  |  | Buraco · pontuação 0,74 · ±4,3 m     |  | Visto em 21/12 07:00 · ±4,3 m        |
|               / ◉ \                  |  | Gravidade  (Baixa) (Média) (Alta)    |  | É o mesmo problema de:               |
|   ◉           \___/        ◉         |  | Motivo [_______________________]     |  | ( ) …0001 A revisar · 7,5 m   [Foto] |
+--------------------------------------+  +--------------------------------------+  | ( ) …0003 Atribuída · 7,5 m   [Foto] |
| ▬ (folha inferior)                   |  | [Descartar]  [Pular]  [Confirmar]    |  | ( ) É outro problema                 |
| Buraco · A revisar · prioridade 40   |  |                                      |  | ( ) Não é um problema                |
| Ponto estimado · margem de ±4,3 m    |  |                                      |  | Motivo [_______________________]     |
| [Ver foto e detalhes]                |  |                                      |  +--------------------------------------+
|                                      |  |                                      |  | [Salvar decisão]                     |
+--------------------------------------+  +--------------------------------------+  +--------------------------------------+
```

```
+--------------------------------------+  +--------------------------------------+
| ← Buraco · Reparo informado    v7    |  | ← Buraco · Em atendimento            |
+--------------------------------------+  +--------------------------------------+
| [ Antes ] [ Depois ]  <- abas        |  |           foto tratada               |
|           foto tratada               |  | Ponto corrigido por pessoa           |
| Ponto estimado · ±5,2 m              |  | [Ver no mapa]                        |
| [Ver no mapa] [Corrigir ponto…]      |  | O que foi feito? (obrigatório)       |
| Prioridade 69  [Por que 69?]         |  | [______________________________]     |
| ▸ Passagens (2)   ▸ Histórico (7)    |  | Só texto nesta versão. A foto do     |
| Motivo [_______________________]     |  | reparo vem da próxima passagem do    |
+--------------------------------------+  | veículo.                             |
| [Pedir retorno] [Conferir e fechar]  |  +--------------------------------------+
|                                      |  | [Informar reparo]                    |
+--------------------------------------+  +--------------------------------------+
```

## 3. Estados das telas
| Tela | Carregando | Vazio | Falha recuperável (429, 503, rede) |
|---|---|---|---|
| Acesso | "Entrando…", botão desabilitado | — | "Não foi possível entrar agora. Tente de novo." |
| Mapa | mapa base e faixa "Carregando ocorrências…" | "Nenhuma ocorrência nesta área com estes filtros." e [Limpar filtros] | faixa com [Tentar de novo]; os pontos já carregados permanecem |
| Candidatas e pendências | esqueleto do item | "Nada a revisar agora." | [Tentar de novo]; gravidade, opção e motivo são mantidos |
| Ficha | esqueleto; espaço reservado para a foto | "Ainda não há foto depois do reparo." | foto, histórico e dados falham separadamente |
| Lista do dia; Cobertura; Dispositivos | linhas-esqueleto | "Nenhuma ocorrência para hoje."; "Sem turnos no período."; "Nenhum aparelho cadastrado." | [Tentar de novo]; ao emitir código: "O código não foi emitido." |
| Exportação | "Preparando arquivo…" | arquivo só com cabeçalho: "Nenhuma ocorrência com estes filtros." | "A exportação falhou. Nada foi baixado." |

Na Cobertura, `discard_counts` nulo vira "turno em aberto, sem contagem", nunca zero. Área sem ponto de captura é "sem foto", não "sem problema".

### 3.1 Mensagens por código de erro
| Código | Texto e comportamento |
|---|---|
| 401 `token_expired` | Renova uma vez no provedor de identidade e repete a leitura. Se falhar: "Sua sessão expirou. Entre de novo para continuar.", com volta ao mesmo endereço |
| 401 `credential_invalid` | "Não foi possível confirmar seu acesso. Entre de novo." Sem renovação automática |
| 403 `role_forbidden` | "Seu perfil não permite esta ação." Nada é gravado; a tela relê `GET /v1/me` |
| 403 `no_membership` | Tela inteira: "Seu usuário não tem acesso ativo. Fale com o administrador do município." Sem citar outro município |
| 403 `wrong_principal` | "Este acesso não serve para o painel. Entre com seu usuário." |
| 404 `not_found` | "Não encontrado ou fora do seu acesso." A API não distingue os casos, e a interface também não |
| 409 `version_conflict` em ocorrência | "Esta ocorrência mudou enquanto você trabalhava. Atualizamos os dados. Confira e repita a ação se ainda fizer sentido." |
| 409 `version_conflict` em pendência | "Chegou outra detecção para esta pendência. Veja todas antes de decidir." |
| 409 `review_already_resolved` | "Outra pessoa já decidiu esta pendência." Mostra a decisão e segue para a próxima |
| 409 `idempotency_conflict` | "Não foi possível confirmar o envio. Confira a situação atual antes de repetir." |
| 409 `privacy_pending` | No lugar da foto: "Imagem em tratamento de privacidade. Tente mais tarde." e [Tentar de novo] |
| 409 `privacy_failed` | "Imagem indisponível: o tratamento de privacidade falhou." Sem nova tentativa e sem opção de ver o original |
| 422 `invalid_transition` e `evidence_not_eligible` | "Esta ação não vale mais na situação atual." e "Esta foto não serve para conferir o reparo." Relê o registro |
| 422 `invalid_request` | Mensagem junto ao campo, quando identificável; senão, "Revise os dados enviados." |
| 429 e 503 | "Muitas tentativas. Aguarde um instante." e "Serviço indisponível no momento." Respeita `Retry-After`; ação só é repetida pela pessoa |

Toda mensagem de erro pode mostrar "Código para suporte" com o `request_id`. A interface usa seu próprio texto, não `message`. O 401 `device_revoked` é do aparelho; o painel não o recebe.

### 3.2 Regras comuns
- **Dois identificadores.** `client_request_id` é um UUID criado pela interface por decisão da pessoa. Se a rede cair sem resposta, [Tentar de novo] reenvia o mesmo corpo com a mesma chave. Se a pessoa mudar algo, ou depois de um 409, a chave é nova. `request_id` vem da API e só serve para suporte.
- **Depois de 409 por versão:** não reenvia; relê o registro; mantém motivo, gravidade e opção; recalcula os botões; usa a nova `expected_version`.
- **Sessão:** o texto digitado fica só na memória da aba. Filtros e ocorrência aberta ficam no endereço, sem token nem coordenada.
- **Recarregar a página:** nada é reenviado; a tela mostra a situação gravada.
- **Foto tratada:** a URL vale 60 s. É pedida quando a foto vai aparecer e, se `expires_at` passou, pedida de novo uma vez. Não vai para armazenamento do navegador nem para log.

## 4. Matriz de permissões
Fonte: `x-papeis` do YAML e §3.4 do A2. O detalhe de escopo e de ações por papel é **[P]** do A2. A interface só esconde botões; quem autoriza é a API.

| Ação | municipal_admin | reviewer | field_operator | auditor |
|---|---|---|---|---|
| Escopo | Todo o município | Sua secretaria e as sem secretaria; sem secretaria no vínculo, todo o município | Só as atribuídas a ele | Todo o município, leitura |
| Mapa, lista do dia, ficha e foto tratada | Sim | Sim | Sim | Sim |
| Iniciar atendimento, informar reparo | Sim | Sim | Sim | 403 |
| As outras nove ações; decidir pendência | Sim | Sim | 403 | 403 |
| Ver pendências | Sim | Sim | 403 | Sim |
| Cobertura | Sim | Sim | 403 | Sim |
| Exportar CSV | Sim | 403 | 403 | Sim |
| Dispositivos: listar, emitir código, revogar | Sim | 403 | 403 | 403 |

Fora do escopo a resposta é 404, não 403. Nada no contrato impede que a mesma pessoa informe e confira um reparo (P3).

**Ações por situação (A2 §5.2).** A revisar: confirmar, descartar, corrigir. Confirmada e Reaberta: atribuir, descartar, corrigir. Atribuída: iniciar atendimento, informar reparo, trocar responsável, corrigir. Em atendimento: informar reparo, corrigir. Reparo informado: conferir reparo (com foto elegível), pedir retorno, corrigir. Encerrada: reabrir (com pendência aberta), corrigir. Descartada: nenhuma.

## 5. Lacunas do contrato
As rotas de cada tela estão no §1. O painel não usa `/v1/device/*`, `/v1/shifts*`, `/v1/photos*`, `/healthz` nem `/readyz`.

| Lacuna | Situação | Resultado |
|---|---|---|
| L1 Sessão | **Respondida** | `GET /v1/me`. Nome e e-mail vêm do provedor de identidade |
| L2 Secretarias e responsáveis | **Aberta em parte** | Secretarias: `GET /v1/departments`. Nenhuma rota lista responsáveis (A2 D-12), então **a tela de atribuir não tem como oferecer a escolha** |
| L3 Corpos; L4 ações | **Respondidas** | Corpos no YAML; 11 ações, com as três novas (ADR D-06) |
| L7 Origem do ponto; L8 área marcada | **Respondidas** | `position_method`, com `uncertainty_m` nulo possível; `bbox` e `confidence`. Sem miniaturas |
| L5 Ações permitidas na ficha; L6 filtros e total | **Respondidas: fora da v1** | A interface aplica o §4; uma situação por vez, sem filtro de tipo ou responsável e sem total |
| L9 Endereço; L10 foto do reparo pela equipe | **Respondidas: fora da v1** | Coordenada e margem; reparo só por texto (ADR D-21) |
| L11 Candidato a verificação | **Respondida** | Pendência `verificacao` e evento `passagem_sem_deteccao` |
| L12 Lista do dia e cobertura; L13 CSV | **Abertas em parte** | Parâmetros e colunas definidos; faltam a "proximidade configurada" (A2 I-15) e o limite de linhas do CSV |
| L14 Mapa base | **Aberta** | Provedor e atribuição indefinidos |

**Lacunas novas:**

- **L15. Nomes.** `actor_id` e `assigned_to` são UUID, sem nome de exibição. O histórico não diz quem agiu. É dado pessoal e precisa de decisão (A2 D-12).
- **L16. Margem de ponto corrigido.** O contrato não diz quanto vale `uncertainty_m` com `position_method = manual`. Os mocks usam nulo.
- **L17. Gravidade errada** não pode ser corrigida (A2 D-15). A tela avisa antes de confirmar.
- **L18. Usuário sem segundo fator** não tem código próprio (A2 D-14). Hoje a tela não consegue pedir o segundo fator em vez de novo acesso.
- **L19. Direção.** `direcao_divergente` pede decisão sobre direção, mas a detecção não traz `heading_deg`.
- **L20. Lista do dia.** Não está dito quais situações entram. O mock usa Confirmada, Atribuída, Em atendimento e Reaberta [P].
- **L21. Filas.** `department` não tem valor para "sem secretaria", que é o caso comum das candidatas. `GET /v1/reviews` não filtra por ocorrência, então a ficha teria de percorrer a fila para achar a sua. Também não está dito quem vê a pendência com candidatas de duas secretarias.
- **L22. Dispositivo.** Sem apelido, a pessoa pode revogar o aparelho errado. Código emitido e não usado não pode ser cancelado.
- **L23. Reparo contestado.** O A4 (§5, V2) admite vincular a detecção sem mudar o estado; o YAML só aceita `descartar`. Os dois precisam dizer o mesmo.

## 6. Dados de mock — SINTÉTICO
Tudo abaixo é inventado para desenhar telas e escrever testes. Não é medição, não representa cidade real e não pode aparecer em ambiente real. Cada bloco é o corpo exato do contrato, sem campos extras. `[]` indica corpos independentes em lista; "por chave" indica um objeto em que cada chave é o nome do schema. Instante de referência: 2026-12-22T12:00:00Z.

### 6.1 Sessão e secretarias
Schema `por chave`. Reviewer, field_operator, municipal_admin e auditor do município A; municipal_admin do B:
```json
{
  "Me[]": [{"user_id": "0a6d1c1e-1111-4a11-8a11-000000000001", "role": "reviewer", "department_id": "d0000000-0000-4000-8000-0000000000a1", "municipality": {"id": "aaaaaaaa-0000-4000-8000-00000000000a", "name": "Município Sintético A", "timezone": "America/Sao_Paulo"}}, {"user_id": "0a6d1c1e-2222-4a22-8a22-000000000002", "role": "field_operator", "department_id": "d0000000-0000-4000-8000-0000000000a1", "municipality": {"id": "aaaaaaaa-0000-4000-8000-00000000000a", "name": "Município Sintético A", "timezone": "America/Sao_Paulo"}}, {"user_id": "0a6d1c1e-5555-4a55-8a55-000000000005", "role": "municipal_admin", "department_id": null, "municipality": {"id": "aaaaaaaa-0000-4000-8000-00000000000a", "name": "Município Sintético A", "timezone": "America/Sao_Paulo"}}, {"user_id": "0a6d1c1e-6666-4a66-8a66-000000000006", "role": "auditor", "department_id": null, "municipality": {"id": "aaaaaaaa-0000-4000-8000-00000000000a", "name": "Município Sintético A", "timezone": "America/Sao_Paulo"}}, {"user_id": "0a6d1c1e-3333-4a33-8a33-000000000003", "role": "municipal_admin", "department_id": null, "municipality": {"id": "bbbbbbbb-0000-4000-8000-00000000000b", "name": "Município Sintético B", "timezone": "America/Sao_Paulo"}}],
  "DepartmentList": {"items": [{"id": "d0000000-0000-4000-8000-0000000000a1", "name": "Obras", "type": "obras"}, {"id": "d0000000-0000-4000-8000-0000000000a2", "name": "Limpeza urbana", "type": "limpeza"}]}
}
```

### 6.2 Ocorrências
Schema `OccurrencePage`. Município A, visto por municipal_admin: as oito situações, mais reparo contestado (…0009) e possível reabertura (…0010):
```json
{"items": [
  {"id": "3f1c0000-0000-4000-8000-000000000001", "type": "buraco", "status": "candidate", "department_id": null, "estimate_point": {"lat": -23.5512, "lon": -46.6341}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "priority": 40, "priority_factors": {"gravidade": {"value": 0.5, "known": false}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.1, "known": true}, "reincidencia": {"value": 0.3333, "known": true}, "reference_at": "2026-12-22T12:00:00Z"}, "priority_version": "v1", "version": 1, "first_seen_at": "2026-12-19T12:00:00Z", "last_seen_at": "2026-12-19T12:00:00Z", "assigned_to": null},
  {"id": "3f1c0000-0000-4000-8000-000000000002", "type": "descarte_irregular", "status": "confirmed", "department_id": "d0000000-0000-4000-8000-0000000000a2", "estimate_point": {"lat": -23.5498, "lon": -46.632}, "uncertainty_m": null, "position_method": "capture_point", "priority": 43, "priority_factors": {"gravidade": {"value": 0.5, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.2333, "known": true}, "reincidencia": {"value": 0.3333, "known": true}, "reference_at": "2026-12-22T12:00:00Z"}, "priority_version": "v1", "version": 2, "first_seen_at": "2026-12-15T12:00:00Z", "last_seen_at": "2026-12-15T12:00:00Z", "assigned_to": null},
  {"id": "3f1c0000-0000-4000-8000-000000000003", "type": "buraco", "status": "assigned", "department_id": "d0000000-0000-4000-8000-0000000000a1", "estimate_point": {"lat": -23.5511, "lon": -46.634}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "priority": 65, "priority_factors": {"gravidade": {"value": 1, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.3, "known": true}, "reincidencia": {"value": 0.6667, "known": true}, "reference_at": "2026-12-22T12:00:00Z"}, "priority_version": "v1", "version": 4, "first_seen_at": "2026-12-13T12:00:00Z", "last_seen_at": "2026-12-20T09:20:00Z", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002"},
  {"id": "3f1c0000-0000-4000-8000-000000000004", "type": "buraco", "status": "in_progress", "department_id": "d0000000-0000-4000-8000-0000000000a1", "estimate_point": {"lat": -23.552, "lon": -46.6352}, "uncertainty_m": null, "position_method": "manual", "priority": 51, "priority_factors": {"gravidade": {"value": 0.5, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.4667, "known": true}, "reincidencia": {"value": 0.6667, "known": true}, "reference_at": "2026-12-22T12:00:00Z"}, "priority_version": "v1", "version": 6, "first_seen_at": "2026-12-08T12:00:00Z", "last_seen_at": "2026-12-14T10:00:00Z", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002"},
  {"id": "3f1c0000-0000-4000-8000-000000000005", "type": "buraco", "status": "repair_reported", "department_id": "d0000000-0000-4000-8000-0000000000a1", "estimate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 5.2, "position_method": "ground_plane_v0", "priority": 69, "priority_factors": {"gravidade": {"value": 1, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.5, "known": true}, "reincidencia": {"value": 0.6667, "known": true}, "reference_at": "2026-12-16T10:00:00Z"}, "priority_version": "v1", "version": 7, "first_seen_at": "2026-12-01T10:00:00Z", "last_seen_at": "2026-12-08T10:00:00Z", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002"},
  {"id": "3f1c0000-0000-4000-8000-000000000006", "type": "descarte_irregular", "status": "verified_closed", "department_id": "d0000000-0000-4000-8000-0000000000a2", "estimate_point": {"lat": -23.5489, "lon": -46.6311}, "uncertainty_m": 7.1, "position_method": "ground_plane_v0", "priority": 48, "priority_factors": {"gravidade": {"value": 0.5, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.5, "known": true}, "reincidencia": {"value": 0.3333, "known": true}, "reference_at": "2026-12-16T08:30:00Z"}, "priority_version": "v1", "version": 7, "first_seen_at": "2026-12-01T08:30:00Z", "last_seen_at": "2026-12-01T08:30:00Z", "assigned_to": "0a6d1c1e-4444-4a44-8a44-000000000004"},
  {"id": "3f1c0000-0000-4000-8000-000000000007", "type": "buraco", "status": "rejected", "department_id": null, "estimate_point": {"lat": -23.553, "lon": -46.636}, "uncertainty_m": 6.4, "position_method": "ground_plane_v0", "priority": 39, "priority_factors": {"gravidade": {"value": 0.5, "known": false}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.0333, "known": true}, "reincidencia": {"value": 0.3333, "known": true}, "reference_at": "2026-12-11T12:00:00Z"}, "priority_version": "v1", "version": 2, "first_seen_at": "2026-12-10T12:00:00Z", "last_seen_at": "2026-12-10T12:00:00Z", "assigned_to": null},
  {"id": "3f1c0000-0000-4000-8000-000000000008", "type": "buraco", "status": "reopened", "department_id": "d0000000-0000-4000-8000-0000000000a1", "estimate_point": {"lat": -23.5475, "lon": -46.63}, "uncertainty_m": 4.6, "position_method": "ground_plane_v0", "priority": 63, "priority_factors": {"gravidade": {"value": 1, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.0333, "known": true}, "reincidencia": {"value": 1, "known": true}, "reference_at": "2026-12-22T12:00:00Z"}, "priority_version": "v1", "version": 9, "first_seen_at": "2026-11-20T12:00:00Z", "last_seen_at": "2026-12-20T11:00:00Z", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002"},
  {"id": "3f1c0000-0000-4000-8000-000000000009", "type": "buraco", "status": "repair_reported", "department_id": "d0000000-0000-4000-8000-0000000000a1", "estimate_point": {"lat": -23.554, "lon": -46.637}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "priority": 46, "priority_factors": {"gravidade": {"value": 0.5, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.4, "known": true}, "reincidencia": {"value": 0.3333, "known": true}, "reference_at": "2026-12-17T12:00:00Z"}, "priority_version": "v1", "version": 5, "first_seen_at": "2026-12-05T12:00:00Z", "last_seen_at": "2026-12-05T12:00:00Z", "assigned_to": "0a6d1c1e-4444-4a44-8a44-000000000004"},
  {"id": "3f1c0000-0000-4000-8000-000000000010", "type": "buraco", "status": "verified_closed", "department_id": "d0000000-0000-4000-8000-0000000000a1", "estimate_point": {"lat": -23.546, "lon": -46.629}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "priority": 69, "priority_factors": {"gravidade": {"value": 1, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.5, "known": true}, "reincidencia": {"value": 0.6667, "known": true}, "reference_at": "2026-12-10T12:00:00Z"}, "priority_version": "v1", "version": 8, "first_seen_at": "2026-11-25T12:00:00Z", "last_seen_at": "2026-12-02T12:00:00Z", "assigned_to": "0a6d1c1e-4444-4a44-8a44-000000000004"}
], "next_cursor": null}
```

Memória de cálculo, pela regra do A4 §4.1: `35·gravidade + 20·via + 15·equipamento + 20·min(dias/30; 1) + 10·min(turnos; 3)/3`, com arredondamento de meio para cima. Via e equipamento público são desconhecidos em todas e valem 0,5. Os fatores dos mocks têm quatro casas.

| Ocorrência | Gravidade | Idade: de → até | Dias | Turnos | Bruto | Prioridade | Motivo da data final |
|---|---|---|---:|---:|---:|---:|---|
| …0001 | desconhecida | 19/12 12:00Z → 22/12 12:00Z | 3 | 1 | 40,3333 | 40 | leitura |
| …0002 | 0,5 | 15/12 12:00Z → 22/12 12:00Z | 7 | 1 | 43,0000 | 43 | leitura |
| …0003 | 1 | 13/12 12:00Z → 22/12 12:00Z | 9 | 2 | 65,1667 | 65 | leitura |
| …0004 | 0,5 | 08/12 12:00Z → 22/12 12:00Z | 14 | 2 | 51,0000 | 51 | leitura |
| …0005 | 1 | 01/12 10:00Z → 16/12 10:00Z | 15 | 2 | 69,1667 | 69 | congelada no reparo |
| …0006 | 0,5 | 01/12 08:30Z → 16/12 08:30Z | 15 | 1 | 48,3333 | 48 | congelada no reparo |
| …0007 | desconhecida | 10/12 12:00Z → 11/12 12:00Z | 1 | 1 | 39,0000 | 39 | último cálculo, no descarte |
| …0008 | 1 | 21/12 12:00Z → 22/12 12:00Z | 1 | 3 | 63,1667 | 63 | conta da reabertura |
| …0009 | 0,5 | 05/12 12:00Z → 17/12 12:00Z | 12 | 1 | 46,3333 | 46 | congelada no reparo |
| …0010 | 1 | 25/11 12:00Z → 10/12 12:00Z | 15 | 2 | 69,1667 | 69 | congelada no reparo |

Schema `OccurrencePage`. Município B, na mesma posição da …0005; nunca pode aparecer para usuário do A:
```json
{"items": [{"id": "9b2e0000-0000-4000-8000-000000000001", "type": "buraco", "status": "candidate", "department_id": null, "estimate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "priority": 40, "priority_factors": {"gravidade": {"value": 0.5, "known": false}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.0667, "known": true}, "reincidencia": {"value": 0.3333, "known": true}, "reference_at": "2026-12-22T12:00:00Z"}, "priority_version": "v1", "version": 1, "first_seen_at": "2026-12-20T12:00:00Z", "last_seen_at": "2026-12-20T12:00:00Z", "assigned_to": null}], "next_cursor": null}
```

`GET /v1/day-list` usa o mesmo schema. Para o field_operator …0002, devolve os itens …0003, …0008, …0004 acima, nessa ordem.

### 6.3 Ficha da ocorrência …0005
Schema `OccurrenceDetail`:
```json
{"occurrence": {"id": "3f1c0000-0000-4000-8000-000000000005", "type": "buraco", "status": "repair_reported", "department_id": "d0000000-0000-4000-8000-0000000000a1", "estimate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 5.2, "position_method": "ground_plane_v0", "priority": 69, "priority_factors": {"gravidade": {"value": 1, "known": true}, "classe_via": {"value": 0.5, "known": false}, "proximidade_equipamento": {"value": 0.5, "known": false}, "idade": {"value": 0.5, "known": true}, "reincidencia": {"value": 0.6667, "known": true}, "reference_at": "2026-12-16T10:00:00Z"}, "priority_version": "v1", "version": 7, "first_seen_at": "2026-12-01T10:00:00Z", "last_seen_at": "2026-12-08T10:00:00Z", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002"},
"observations": [
  {"detection_id": "de7c0000-0000-4000-8000-000000000001", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7a", "captured_at": "2026-12-01T10:00:00Z", "class_code": "buraco", "confidence": 0.82, "bbox": {"x_min": 0.41, "y_min": 0.62, "x_max": 0.58, "y_max": 0.79}, "candidate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 5.2, "position_method": "ground_plane_v0", "quality_flags": [], "privacy_state": "approved", "model_version_id": "30de0000-0000-4000-8000-000000000001", "link_type": "observacao", "linked_at": "2026-12-01T10:00:30Z"},
  {"detection_id": "de7c0000-0000-4000-8000-000000000002", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7b", "captured_at": "2026-12-08T10:00:00Z", "class_code": "buraco", "confidence": 0.77, "bbox": {"x_min": 0.41, "y_min": 0.62, "x_max": 0.58, "y_max": 0.79}, "candidate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 5.2, "position_method": "ground_plane_v0", "quality_flags": [], "privacy_state": "approved", "model_version_id": "30de0000-0000-4000-8000-000000000001", "link_type": "observacao", "linked_at": "2026-12-08T10:00:30Z"}
], "history": {"items": [
  {"id": "e7e00000-0000-4000-8000-000000000007", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "event_type": "passagem_sem_deteccao", "actor_type": "worker", "actor_id": "detector", "reason": null, "client_request_id": null, "after": {"evidence_photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7c"}, "version": 7, "timestamp": "2026-12-18T10:05:00Z"},
  {"id": "e7e00000-0000-4000-8000-000000000006", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "event_type": "reportar_reparo", "actor_type": "user", "actor_id": "0a6d1c1e-2222-4a22-8a22-000000000002", "reason": "Tapa-buraco executado.", "client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f06", "after": {"status": "repair_reported"}, "version": 6, "timestamp": "2026-12-16T10:00:00Z"},
  {"id": "e7e00000-0000-4000-8000-000000000005", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "event_type": "iniciar_atendimento", "actor_type": "user", "actor_id": "0a6d1c1e-2222-4a22-8a22-000000000002", "reason": "Equipe no local.", "client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f05", "after": {"status": "in_progress"}, "version": 5, "timestamp": "2026-12-15T11:00:00Z"},
  {"id": "e7e00000-0000-4000-8000-000000000004", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "event_type": "atribuir", "actor_type": "user", "actor_id": "0a6d1c1e-1111-4a11-8a11-000000000001", "reason": "Equipe da região.", "client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f04", "after": {"status": "assigned", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002"}, "version": 4, "timestamp": "2026-12-10T09:00:00Z"},
  {"id": "e7e00000-0000-4000-8000-000000000003", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "event_type": "confirmar", "actor_type": "user", "actor_id": "0a6d1c1e-1111-4a11-8a11-000000000001", "reason": "Buraco visível na imagem tratada.", "client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f03", "after": {"status": "confirmed", "severity": 1}, "version": 3, "timestamp": "2026-12-09T16:00:00Z"},
  {"id": "e7e00000-0000-4000-8000-000000000002", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "event_type": "observacao_vinculada", "actor_type": "worker", "actor_id": "detector", "reason": null, "client_request_id": null, "version": 2, "timestamp": "2026-12-08T10:00:30Z"},
  {"id": "e7e00000-0000-4000-8000-000000000001", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "event_type": "candidata_criada", "actor_type": "worker", "actor_id": "detector", "reason": null, "client_request_id": null, "after": {"status": "candidate"}, "version": 1, "timestamp": "2026-12-01T10:00:30Z"}
], "next_cursor": null}}
```

### 6.4 Pendências e decisões
Schema `ReviewPage`. Passagem sem detecção, reparo contestado, associação com duas candidatas, reabertura com duas detecções:
```json
{"items": [
  {"id": "5e0c0000-0000-4000-8000-000000000002", "kind": "verificacao", "reason": "passagem_sem_deteccao", "state": "open", "created_at": "2026-12-18T10:05:00Z", "last_seen_at": "2026-12-18T10:00:00Z", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7c", "captured_at": "2026-12-18T10:00:00Z", "privacy_state": "approved", "occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "detection_count": 0, "detection": null, "additional_detections": [], "candidates": [{"occurrence_id": "3f1c0000-0000-4000-8000-000000000005", "status": "repair_reported", "distance_m": 0}], "resolution": null, "resolved_occurrence_id": null, "resolved_by": null, "resolved_at": null},
  {"id": "5e0c0000-0000-4000-8000-000000000003", "kind": "verificacao", "reason": "reparo_contestado", "state": "open", "created_at": "2026-12-20T10:02:00Z", "last_seen_at": "2026-12-20T10:00:00Z", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e91", "captured_at": "2026-12-20T10:00:00Z", "privacy_state": "approved", "occurrence_id": "3f1c0000-0000-4000-8000-000000000009", "detection_count": 1, "detection": {"detection_id": "de7c0000-0000-4000-8000-000000000091", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e91", "captured_at": "2026-12-20T10:00:00Z", "class_code": "buraco", "confidence": 0.79, "bbox": {"x_min": 0.4, "y_min": 0.6, "x_max": 0.55, "y_max": 0.75}, "candidate_point": {"lat": -23.55401, "lon": -46.637}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "quality_flags": [], "privacy_state": "approved", "model_version_id": "30de0000-0000-4000-8000-000000000001"}, "additional_detections": [], "candidates": [{"occurrence_id": "3f1c0000-0000-4000-8000-000000000009", "status": "repair_reported", "distance_m": 1.1}], "resolution": null, "resolved_occurrence_id": null, "resolved_by": null, "resolved_at": null},
  {"id": "5e0c0000-0000-4000-8000-000000000001", "kind": "associacao", "reason": "candidatas_multiplas", "state": "open", "created_at": "2026-12-21T10:02:00Z", "last_seen_at": "2026-12-21T10:00:00Z", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e90", "captured_at": "2026-12-21T10:00:00Z", "privacy_state": "approved", "occurrence_id": null, "detection_count": 1, "detection": {"detection_id": "de7c0000-0000-4000-8000-000000000090", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e90", "captured_at": "2026-12-21T10:00:00Z", "class_code": "buraco", "confidence": 0.74, "bbox": {"x_min": 0.4, "y_min": 0.6, "x_max": 0.55, "y_max": 0.75}, "candidate_point": {"lat": -23.55115, "lon": -46.63405}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "quality_flags": [], "privacy_state": "approved", "model_version_id": "30de0000-0000-4000-8000-000000000001"}, "additional_detections": [], "candidates": [{"occurrence_id": "3f1c0000-0000-4000-8000-000000000001", "status": "candidate", "distance_m": 7.5}, {"occurrence_id": "3f1c0000-0000-4000-8000-000000000003", "status": "assigned", "distance_m": 7.5}], "resolution": null, "resolved_occurrence_id": null, "resolved_by": null, "resolved_at": null},
  {"id": "5e0c0000-0000-4000-8000-000000000004", "kind": "reabertura", "reason": "possivel_reabertura", "state": "open", "created_at": "2026-12-21T11:02:00Z", "last_seen_at": "2026-12-22T10:00:00Z", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e92", "captured_at": "2026-12-21T11:00:00Z", "privacy_state": "approved", "occurrence_id": "3f1c0000-0000-4000-8000-000000000010", "detection_count": 2, "detection": {"detection_id": "de7c0000-0000-4000-8000-000000000092", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e92", "captured_at": "2026-12-21T11:00:00Z", "class_code": "buraco", "confidence": 0.81, "bbox": {"x_min": 0.4, "y_min": 0.6, "x_max": 0.55, "y_max": 0.75}, "candidate_point": {"lat": -23.54601, "lon": -46.62901}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "quality_flags": [], "privacy_state": "approved", "model_version_id": "30de0000-0000-4000-8000-000000000001"}, "additional_detections": [{"detection_id": "de7c0000-0000-4000-8000-000000000093", "photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e93", "captured_at": "2026-12-22T10:00:00Z", "class_code": "buraco", "confidence": 0.77, "bbox": {"x_min": 0.4, "y_min": 0.6, "x_max": 0.55, "y_max": 0.75}, "candidate_point": {"lat": -23.54602, "lon": -46.629}, "uncertainty_m": 4.3, "position_method": "ground_plane_v0", "quality_flags": [], "privacy_state": "approved", "model_version_id": "30de0000-0000-4000-8000-000000000001"}], "candidates": [{"occurrence_id": "3f1c0000-0000-4000-8000-000000000010", "status": "verified_closed", "distance_m": 1.5}], "resolution": null, "resolved_occurrence_id": null, "resolved_by": null, "resolved_at": null}
], "next_cursor": null}
```

Schema `ReviewResolveRequest[]`. Vincular e criar ocorrência (alternativas para a associação), descartar a verificação sem detecção, descartar a reabertura:
```json
[
  {"client_request_id": "77f3b0de-1d0a-4b7e-9d8c-2f0c6a1e5b01", "expected_detection_count": 1, "resolution": "vincular", "reason": "Mesmo buraco, visto na foto tratada.", "occurrence_id": "3f1c0000-0000-4000-8000-000000000003"},
  {"client_request_id": "77f3b0de-1d0a-4b7e-9d8c-2f0c6a1e5b02", "expected_detection_count": 1, "resolution": "criar_ocorrencia", "reason": "É outro buraco, entre os dois."},
  {"client_request_id": "77f3b0de-1d0a-4b7e-9d8c-2f0c6a1e5b03", "expected_detection_count": 0, "resolution": "descartar", "reason": "A foto não mostra o ponto do reparo."},
  {"client_request_id": "77f3b0de-1d0a-4b7e-9d8c-2f0c6a1e5b04", "expected_detection_count": 2, "resolution": "descartar", "reason": "Remendo com sombra, não é buraco."}
]
```

### 6.5 As 11 ações, respostas e erros
Alvo de cada corpo, em ordem: …0001, …0001, …0001, …0008, …0003, …0004, …0009, …0005, …0010, …0003, …0003. São alternativas independentes sobre os dados do §6.2, não uma sequência.

Schema `HumanEventRequest[]`:
```json
[
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f11", "expected_version": 1, "action": "confirmar", "reason": "Buraco visível na imagem tratada.", "payload": {"severity": 0.5, "department_id": "d0000000-0000-4000-8000-0000000000a1"}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f12", "expected_version": 1, "action": "rejeitar", "reason": "Sombra, não é buraco.", "payload": {}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f13", "expected_version": 1, "action": "corrigir", "reason": "O buraco fica na outra faixa.", "payload": {"estimate_point": {"lat": -23.55122, "lon": -46.63408}}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f14", "expected_version": 9, "action": "atribuir", "reason": "Equipe da região.", "payload": {"assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002", "department_id": "d0000000-0000-4000-8000-0000000000a1"}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f15", "expected_version": 4, "action": "iniciar_atendimento", "reason": "Equipe no local.", "payload": {}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f16", "expected_version": 6, "action": "reportar_reparo", "reason": "Tapa-buraco executado.", "payload": {}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f17", "expected_version": 5, "action": "pedir_retorno", "reason": "O buraco ainda aparece na foto de 20/12.", "payload": {}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f18", "expected_version": 7, "action": "verificar", "reason": "Reparo conferido nas fotos de antes e depois.", "payload": {"evidence_photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7c"}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f19", "expected_version": 8, "action": "reabrir", "reason": "O buraco voltou no mesmo ponto.", "payload": {"evidence_photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e92"}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f20", "expected_version": 4, "action": "unir", "reason": "São o mesmo buraco.", "payload": {"source_occurrence_ids": ["3f1c0000-0000-4000-8000-000000000001"]}},
  {"client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f21", "expected_version": 4, "action": "separar", "reason": "São dois buracos.", "payload": {"detection_ids": ["de7c0000-0000-4000-8000-000000000032"]}}
]
```

Schema `por chave`. Resposta 201 de `iniciar_atendimento` e evidência tratada, em domínio reservado `.invalid`:
```json
{
  "OccurrenceEvent": {"id": "e7e00000-0000-4000-8000-000000000035", "occurrence_id": "3f1c0000-0000-4000-8000-000000000003", "event_type": "iniciar_atendimento", "actor_type": "user", "actor_id": "0a6d1c1e-2222-4a22-8a22-000000000002", "reason": "Equipe no local.", "client_request_id": "4b0f6d5e-9c1a-4a57-8a44-0d3c1b2a7f15", "before": {"status": "assigned"}, "after": {"status": "in_progress"}, "version": 5, "timestamp": "2026-12-22T12:05:00Z"},
  "EvidenceLink": {"photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7c", "url": "https://storage.invalid/tratado/objeto-aleatorio?assinatura=SINTETICA", "expires_at": "2026-12-22T12:01:00Z"}
}
```

Schema `por chave`. Erros que o painel trata:
```json
{
  "Error401[]": [{"code": "token_expired", "message": "Token expirado.", "request_id": "req-sintetico-0101"}, {"code": "credential_invalid", "message": "Credencial inválida.", "request_id": "req-sintetico-0102"}],
  "Error403[]": [{"code": "role_forbidden", "message": "Seu papel não permite esta ação.", "request_id": "req-sintetico-0103"}, {"code": "no_membership", "message": "Usuário sem vínculo ativo.", "request_id": "req-sintetico-0104"}, {"code": "wrong_principal", "message": "Tipo de credencial não aceito nesta rota.", "request_id": "req-sintetico-0105"}],
  "Error404[]": [{"code": "not_found", "message": "Não encontrado.", "request_id": "req-sintetico-0106"}],
  "Error409[]": [{"code": "version_conflict", "message": "A ocorrência foi alterada.", "request_id": "req-sintetico-0107"}, {"code": "idempotency_conflict", "message": "Chave já usada com outro conteúdo.", "request_id": "req-sintetico-0108"}, {"code": "review_already_resolved", "message": "Pendência já decidida.", "request_id": "req-sintetico-0109"}],
  "ErrorPrivacidade[]": [{"code": "privacy_pending", "message": "A imagem ainda está em tratamento.", "request_id": "req-sintetico-0110"}, {"code": "privacy_failed", "message": "O tratamento da imagem falhou.", "request_id": "req-sintetico-0111"}],
  "Error422[]": [{"code": "invalid_request", "message": "Campo inválido.", "request_id": "req-sintetico-0112"}, {"code": "invalid_transition", "message": "Ação não permitida nesta situação.", "request_id": "req-sintetico-0113"}, {"code": "evidence_not_eligible", "message": "A foto não serve como evidência.", "request_id": "req-sintetico-0114"}],
  "Error[]": [{"code": "rate_limited", "message": "Tente de novo em instantes.", "request_id": "req-sintetico-0115"}, {"code": "unavailable", "message": "Serviço temporariamente indisponível.", "request_id": "req-sintetico-0116"}]
}
```

### 6.6 Cobertura e dispositivos
Schema `CoverageReport`. Um turno encerrado e um aberto:
```json
{"items": [
  {"shift_id": "e7ad652a-2197-48c3-ac65-7d91d5ce6911", "route_id": null, "started_at": "2026-12-21T09:00:00Z", "ended_at": "2026-12-21T12:30:00Z", "photos_received": 4, "photos_processed": 3, "photos_failed": 1, "discard_counts": {"sem_fix": 12, "fix_invalido": 0, "fix_velho": 2, "precisao_baixa": 6, "velocidade_baixa": 4, "qualidade_imagem": 1, "sem_espaco": 0, "camera_indisponivel": 0}, "points": [{"lat": -23.5516, "lon": -46.6341}, {"lat": -23.5514, "lon": -46.6341}, {"lat": -23.5512, "lon": -46.6341}, {"lat": -23.551, "lon": -46.6341}]},
  {"shift_id": "e7ad652a-2197-48c3-ac65-7d91d5ce6912", "route_id": null, "started_at": "2026-12-22T09:00:00Z", "ended_at": null, "photos_received": 2, "photos_processed": 1, "photos_failed": 0, "discard_counts": null, "points": [{"lat": -23.546, "lon": -46.6292}, {"lat": -23.546, "lon": -46.6289}]}
], "next_cursor": null}
```

Schema `por chave`. Lista, emissão de código e revogação:
```json
{
  "DevicePage": {"items": [{"id": "de51ce00-0000-4000-8000-000000000001", "device_public_id": "dev-sintetico-01", "camera_profile": "front-fixed-v1", "created_at": "2026-12-01T12:00:00Z", "last_seen_at": "2026-12-22T11:50:00Z", "revoked_at": null}, {"id": "de51ce00-0000-4000-8000-000000000002", "device_public_id": "dev-sintetico-02", "camera_profile": "front-fixed-v1", "created_at": "2026-12-01T12:30:00Z", "last_seen_at": "2026-12-09T18:00:00Z", "revoked_at": "2026-12-10T12:00:00Z"}, {"id": "de51ce00-0000-4000-8000-000000000003", "device_public_id": "dev-sintetico-03", "camera_profile": "front-fixed-v1", "created_at": "2026-12-22T11:00:00Z", "last_seen_at": null, "revoked_at": null}], "next_cursor": null},
  "EnrollmentCodeRequest": {"camera_profile": "front-fixed-v1"},
  "EnrollmentCode": {"enrollment_code_id": "c0de0000-0000-4000-8000-000000000001", "enrollment_code": "SINTETICO-0000-0000", "expires_at": "2026-12-22T12:15:00Z"},
  "DeviceRevokeRequest": {"reason": "Aparelho extraviado."},
  "Device": {"id": "de51ce00-0000-4000-8000-000000000001", "device_public_id": "dev-sintetico-01", "camera_profile": "front-fixed-v1", "created_at": "2026-12-01T12:00:00Z", "last_seen_at": "2026-12-22T11:50:00Z", "revoked_at": "2026-12-22T12:05:00Z"}
}
```

## 7. Textos da interface (pt-BR)
Situações: candidate → **A revisar**; confirmed → **Confirmada**; assigned → **Atribuída**; in_progress → **Em atendimento**; repair_reported → **Reparo informado**; verified_closed → **Encerrada (reparo conferido)**; rejected → **Descartada**; reopened → **Reaberta**. Tipos: `buraco` → **Buraco**; `descarte_irregular` → **Entulho / descarte irregular**. Gravidade: 0 → **Baixa**; 0,5 → **Média**; 1 → **Alta**; `known = false` → **Não informada**. Não usar "ordem de serviço": o R1 não tem essa entidade.

Ações: `confirmar` Confirmar · `rejeitar` Descartar · `corrigir` Corrigir ponto · `atribuir` Atribuir · `iniciar_atendimento` Iniciar atendimento · `reportar_reparo` Informar reparo · `pedir_retorno` Pedir retorno da equipe · `verificar` Conferir reparo e encerrar · `reabrir` Reabrir.

| Local | Texto |
|---|---|
| `ground_plane_v0` | "Ponto estimado · margem de ±5,2 m. Calculado a partir da foto e do GPS do veículo. O círculo é uma estimativa, não uma garantia. Confira no local." |
| `capture_point` | "Local do veículo, não do problema. O sistema não conseguiu calcular o ponto. Se souber o lugar certo, corrija o ponto." |
| `manual` | "Ponto corrigido por pessoa em 14/12/2026." |
| Ao corrigir | "Mova o marcador ou digite a coordenada, e escreva o motivo. O ponto anterior fica no histórico." |
| Aviso fixo na ficha | "O ponto serve para achar o local. Não serve para medir tamanho nem profundidade." |
| Prioridade | "Prioridade 69 de 100. Serve para ordenar o atendimento. Não é base para multa nem sanção." Fator sem dado: "sem dado, conta como valor médio" |
| Foto | "Imagem tratada para ocultar rostos e placas. Se notar algum visível, avise o administrador." |
| Exportação | "Esta exportação fica registrada em seu nome." |
| Mocks | Faixa fixa: "Dados de demonstração (sintéticos)" |

Nunca escrever "localização exata" nem que o problema está dentro do círculo: o nível de confiança de `uncertainty_m` não está definido (P4).

## 8. Acessibilidade
Alvo proposto: nível AA da [WCAG 2.1](https://www.w3.org/TR/WCAG21/) (Recomendação do W3C, 06/05/2025), mais os critérios 2.5.7, 2.5.8 e 3.3.8 da [WCAG 2.2](https://www.w3.org/TR/WCAG22/) (Recomendação do W3C, 12/12/2024). Critérios conferidos nessas páginas em 22/12/2026. Itens sem número são escolha de projeto.

- [ ] A lista oferece os mesmos itens e filtros do mapa, com fotos descritas em texto alternativo (1.1.1, A).
- [ ] Tudo funciona por teclado (2.1.1, A), sem prender o foco (2.1.2, A), em ordem coerente (2.4.3, A) e sem atalho de tecla única (2.1.4, A). Esc fecha diálogo e folha e devolve o foco a quem abriu.
- [ ] Corrigir ponto não depende de arrastar (2.5.7, AA): botões de passo em metros, setas e coordenada digitada.
- [ ] Foco visível (2.4.7, AA); ao trocar de item na fila, o foco vai para o título do item.
- [ ] Contraste de 4,5:1 no texto comum (1.4.3, AA) e de 3:1 em controles e marcadores (1.4.11, AA). Situação e tipo nunca só por cor (1.4.1, A).
- [ ] Alvos de 44×44 px, 48 px na barra do celular. É escolha de projeto: o mínimo AA é 24×24 px, com exceções (2.5.8), e 44×44 px é nível AAA (2.5.5 da WCAG 2.1).
- [ ] Carregamento, erro, 409 e sucesso anunciados sem mover o foco (4.1.3, AA). Erro descrito em texto junto ao campo (3.3.1, A); gravidade e motivo com rótulo (3.3.2, A), e a gravidade como grupo identificável por programa (1.3.1, A).
- [ ] Texto a 200 % (1.4.4, AA) e largura de 320 px sem rolagem nos dois sentidos, fora do mapa (1.4.10, AA).
- [ ] Código do segundo fator aceita colar e preenchimento automático (3.3.8, AA).
- [ ] Página em `pt-BR` (3.1.1, A); datas no fuso do município; vírgula decimal; respeita "reduzir movimento".

## 9. Cenários Playwright para o T07 (especificação)
Todos em 390 px e 1440 px, contra mock da OpenAPI com os dados do §6, salvo dispositivos e exportação, só em 1440 px.

1. **Acesso e sessão:** sem segundo fator não entra; `no_membership` mostra a tela própria; 401 na leitura e no envio volta ao mesmo endereço, sem gravar em dobro.
2. **Dois municípios:** usuário do A não vê `9b2e…` em nenhuma tela nem no CSV; o endereço direto mostra "não encontrado"; nenhuma requisição leva `tenant_id`.
3. **Fluxo completo:** confirma com gravidade, corrige o ponto, atribui (depende de L2), inicia, informa reparo, confere e encerra; nova detecção gera pendência e reabre. O histórico mostra cada passo e versão, também após recarregar.
4. **Gravidade:** confirmar sem escolher não envia requisição e leva o foco ao grupo.
5. **Pendências:** as quatro linhas da tabela do §2.3, cada botão com a chamada indicada; `resolve` nunca leva `verificar`, `reabrir` nem `pedir_retorno`.
6. **409:** versão antiga na ocorrência e `expected_detection_count` antigo na pendência; a tela recarrega, mostra o que mudou, mantém o texto e não reenvia sozinha.
7. **Idempotência:** queda de rede após o envio repete com o mesmo `client_request_id`; nova decisão usa outro; recarregar após o envio não duplica evento.
8. **Papéis e campo:** a matriz do §4 inteira, com 403 `role_forbidden` na chamada direta; na visão de campo, nenhum controle de arquivo ou câmera, e `reportar_reparo` com `payload` vazio.
9. **Foto:** nenhuma chave ou URL de original; URL vencida é pedida de novo uma vez; `privacy_pending` e `privacy_failed` mostram textos diferentes; listas não pedem fotos.
10. **Dispositivos:** o código aparece uma vez e não está no endereço, no armazenamento nem após recarregar; revogar exige motivo e confirmação.
11. **Paginação e exportação:** "Carregar mais" usa o cursor, com até 200 por chamada; no CSV, texto iniciado por caractere de fórmula recebe apóstrofo e coordenada negativa não (ADR D-17).
12. **Acessibilidade e estados:** cenário 3 só com teclado; contraste, foco e alvos; carregando, vazio, 429 e 503 em cada tela; faixa de dados sintéticos sempre visível.

## 10. Perguntas e inconsistências
| Pergunta | Situação | Resposta |
|---|---|---|
| P1 Escopo do reviewer | **Respondida [P]** | Sua secretaria e as sem secretaria (A2 §3.4) |
| P2 Segundo fator do field_operator em campo | **Aberta** | O R1 §5 exige no piloto; falta definir o método no celular |
| P3 Quem confere o reparo | **Respondida em parte** | admin e reviewer. Separar quem informa de quem confere segue aberto |
| P4 Confiança de `uncertainty_m` | **Aberta** | Fórmula provisória do A4 §1.4; método do P90 fica para o T05 (ADR §8) |
| P5 Fator sem dado; P6 escala da gravidade | **Respondidas** | 0,5 com `known = false` (ADR D-04); 0, 0,5 ou 1, obrigatória em `confirmar` (ADR D-05 e §9) |
| P7 Unir e separar no T07 | **Aberta** | Existem no contrato; falta decidir a tela e o destino da ocorrência esvaziada (A2 D-11) |
| P8 Usuários e código de cadastro | **Respondida em parte** | Dispositivos têm tela e rotas. Usuários não têm rota |
| P9 Revisão da imagem tratada antes do uso (R1.1 §4) | **Aberta** | Sem rota nem tela. O original não pode ser visto (ADR §5) |
| P10 Mostrar a pontuação do detector | **Aberta** | Mantida como número, sem faixas |
| P11 Custo por km e tempo de reparo (R9) | **Aberta** | `GET /v1/coverage` não os traz |
| P12 Saúde do dispositivo | **Respondida em parte** | Último contato em Dispositivos e descartes em Cobertura. Bateria, espaço e fila não existem no contrato |

Inconsistências anteriores: I1, I3 e I6 resolvidas pelo ADR (D-06, D-07, D-02 e D-09); I4 resolvida, "gestor" é `municipal_admin`; I5 resolvida por D-21; I7 mantida de propósito (D-14); I2 resolvida em parte, porque `reopened` agora sai para `assigned` ou `rejected`, mas `rejected` não tem volta; I8 respondida no §7; I9 segue aberta com L12.
