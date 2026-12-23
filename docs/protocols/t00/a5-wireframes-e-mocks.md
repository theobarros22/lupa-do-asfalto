# Lupa do Asfalto — wireframes, mocks e matriz de permissões do painel

- **Tarefa:** T00 (preparação de T07)
- **Agente:** A5 — UI/UX
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22
- **Commit base:** bad80f6

Especificação apenas. Nenhum código de produto, nenhum diretório `painel/`. Fontes: R1 (R5–R10, §2, §3, §5, T07), R1.1 e handoff. Onde o R1 não define, o texto diz **a decidir**. O painel mostra sugestões e evidências; toda mudança de estado é ação de uma pessoa. A interface nunca recebe nem exibe a foto original, só a tratada.

## 1. Inventário de telas do MVP

| # | Tela | Objetivo | Quem usa | Dados exibidos | Ações |
|---|---|---|---|---|---|
| 1 | Acesso com segundo fator | Entrar com e-mail/senha e código do segundo fator (Supabase Auth, AAL2) | Todos | Nome do município depois de entrar; erro de credencial sem dizer qual campo falhou | Entrar, informar código, sair |
| 2 | Mapa com filtros e legenda | Ver onde estão as ocorrências e abrir a ficha | admin, reviewer, auditor; field_operator a decidir | Pontos por tipo e situação, círculo de margem do ponto selecionado, contagem carregada, legenda | Filtrar por secretaria e situação, mover/aproximar, selecionar ponto (abre ficha lateral) |
| 3 | Fila de revisão | Decidir uma candidata por vez | reviewer, admin; auditor só lê | Foto tratada, tipo sugerido, pontuação do detector, ponto estimado e margem, nº de passagens | Confirmar, descartar, corrigir ponto, pular (não grava nada) |
| 4 | Ficha da ocorrência | Evidência completa e histórico | Todos, conforme escopo | Foto tratada, ponto estimado com margem, situação, secretaria, responsável, prioridade com fatores, passagens, histórico, par antes/depois | Confirmar, descartar, corrigir ponto, atribuir, iniciar atendimento, informar reparo, conferir reparo, reabrir |
| 5 | Lista do dia | O que atender hoje, em ordem explicável | reviewer, admin, field_operator, auditor | Prioridade, tipo, referência do local, secretaria, situação, motivo da posição na lista | Abrir ficha, filtrar por secretaria |
| 6 | Cobertura | Saber por onde os veículos passaram e com que qualidade | admin, auditor; reviewer a decidir | Turnos, trechos percorridos, qualidade de captura, período | Escolher período e rota |
| 7 | Exportação CSV | Baixar ocorrências filtradas | admin, auditor (R1 §3) | Filtros aplicados, aviso de registro em auditoria | Exportar |
| 8 | Visão de campo (celular) | Equipe vê o que lhe foi atribuído e informa o reparo | field_operator | Lista do dia restrita às atribuídas e ficha reduzida | Iniciar atendimento, informar reparo |

Fora deste documento por estarem fora do MVP (R1 §1): alertas em tempo real, assistente de IA, integração 156, roteirização ótima, iOS. Unir/separar ocorrências existe no contrato de eventos, mas não está nas entregas do T07: **a decidir** (pergunta P7). Gestão de usuários e emissão de código de cadastro de aparelho também não estão no T07 e não foram desenhadas (P8).

## 2. Wireframes

Convenções: `[ ]` botão, `( )` filtro, `◉` ponto, `○` círculo de margem. Listas e mapa não carregam fotos; a foto tratada só é pedida ao abrir a ficha ou o item da fila.

### 2.1 Mapa com ficha lateral — 1440 px

```
+----------------------------------------------------------------------------------------------------------+
| Lupa do Asfalto · Município Sintético A      Mapa | Revisão (12) | Lista do dia | Cobertura    Ana R. ▾  |
+----------------------------------------------------------------------------------------------------------+
| Secretaria (Todas ▾)  Situação (A revisar, Confirmada ▾)  [Limpar filtros]            [Exportar CSV]     |
+---------------------------------------------------------------+------------------------------------------+
|        ◉            ◉                                         | Buraco · A revisar            [Fechar ×] |
|                 ___                                           | +--------------------------------------+ |
|               /  ◉  \   <- ponto selecionado + margem ±8 m    | |        foto tratada (16:9)           | |
|               \_____/                                         | +--------------------------------------+ |
|     ◉                         ◉                               | Ponto estimado · margem de ±8 m          |
| +-- Legenda -----------------+                                | O problema deve estar dentro do círculo. |
| | ● Buraco   ■ Entulho       |                                | Confira no local.                        |
| | cor = situação (ver §7)    |                                | Secretaria: Obras   Prioridade: 57       |
| | ○ margem do ponto estimado |                                | Vista em 2 passagens · última 12/12      |
| +----------------------------+   Mostrando 200. Aproxime o    | [Confirmar] [Descartar] [Corrigir ponto] |
|                                  mapa para ver as demais.     | [Abrir ficha completa]                   |
+---------------------------------------------------------------+------------------------------------------+
```

### 2.2 Mapa com ficha — 390 px

```
+--------------------------------------+
| ☰  Mapa · Município A        Ana ▾   |
| [Filtros (2)]            [Legenda]   |
+--------------------------------------+
|        ◉        ___                  |
|               / ◉ \                  |
|   ◉           \___/        ◉         |
+--------------------------------------+
| ▬ (folha inferior, arrastável)       |
| Buraco · A revisar                   |
| Ponto estimado · margem de ±8 m      |
| [Ver foto e detalhes]                |
+--------------------------------------+
```

No celular a ficha é uma folha inferior; "Ver foto e detalhes" leva à ficha em tela cheia (2.6). Exportar CSV não aparece em 390 px.

### 2.3 Fila de revisão — 1440 px

```
+----------------------------------------------------------------------------------------------------------+
| Revisão · 12 a revisar (carregadas)      Secretaria (Todas ▾)                          Item 3 de 12      |
+-------------------------------------------------------------+--------------------------------------------+
| +---------------------------------------------------------+ | Sugestão do sistema: Buraco                |
| |                                                         | | Pontuação do detector: 0,82 (de 0 a 1)     |
| |              foto tratada, com a área marcada           | | A decisão é sua. O sistema só sugere.      |
| |                                                         | | Ponto estimado · margem de ±8 m            |
| +---------------------------------------------------------+ | +------------- mini mapa ----------------+ |
| Passagens: [07/12 14:25] [12/12 09:10]                      | |            ( ◉ )                       | |
|                                                             | +----------------------------------------+ |
|                                                             | Motivo (obrigatório ao descartar) [______] |
|                                                             | [Confirmar] [Descartar] [Corrigir ponto]   |
|                                                             | [Pular]                    [Abrir ficha]   |
+-------------------------------------------------------------+--------------------------------------------+
```

### 2.4 Fila de revisão — 390 px

```
+--------------------------------------+
| ← Revisão              3 de 12       |
+--------------------------------------+
| +----------------------------------+ |
| |     foto tratada (área marcada)  | |
| +----------------------------------+ |
| Sugestão: Buraco · pontuação 0,82    |
| Ponto estimado · margem de ±8 m      |
| [Ver no mapa]                        |
| Motivo [________________________]    |
+--------------------------------------+
| [Descartar]  [Pular]  [Confirmar]    |  <- barra fixa, alvos de 48 px
+--------------------------------------+
```

### 2.5 Ficha da ocorrência — 1440 px

```
+----------------------------------------------------------------------------------------------------------+
| ← Voltar    Ocorrência 3f1c…0005 · Buraco · Reparo informado                         versão 5            |
+-------------------------------------------------------------+--------------------------------------------+
| ANTES (12/12/2026 09:10)        DEPOIS (21/12/2026 10:02)   | Local                                      |
| +---------------------------+  +---------------------------+| Ponto estimado · margem de ±8 m            |
| |      foto tratada         |  |      foto tratada         || +------------- mini mapa ----------------+ |
| +---------------------------+  +---------------------------+| |            ( ◉ )                       | |
| Passagem posterior sem detecção na mesma área. Isso não     | +----------------------------------------+ |
| fecha a ocorrência: compare as fotos e decida.              | [Corrigir ponto]                           |
|                                                             | Secretaria: Obras · Responsável: Equipe 2  |
| Passagens (3)   [07/12] [12/12] [21/12]                     | Prioridade 57 · regra v1  [Por que 57?]    |
|                                                             |  gravidade 0,8 · via 0,5 · equip. público: |
| Histórico (mais recente primeiro)                           |  sem dado (neutro) · idade 0,4 · reinc. 0,3 |
|  v5 21/12 08:40 Reparo informado — Equipe 2 "tapa-buraco"   |                                            |
|  v4 18/12 07:55 Atendimento iniciado — Equipe 2             | Ações disponíveis nesta situação           |
|  v3 15/12 10:12 Atribuída a Obras/Equipe 2 — Ana R.         | Motivo [______________________________]    |
|  v2 14/12 16:03 Confirmada — Ana R.                         | [Conferir reparo e encerrar]               |
|  v1 07/12 14:31 Candidata criada — sistema                  | [Pedir retorno da equipe]                  |
|  [Carregar mais]                                            |                                            |
+-------------------------------------------------------------+--------------------------------------------+
```

### 2.6 Ficha da ocorrência — 390 px

```
+--------------------------------------+
| ← Buraco · Reparo informado     v5   |
+--------------------------------------+
| [ Antes ] [ Depois ]  <- abas        |
| +----------------------------------+ |
| |          foto tratada            | |
| +----------------------------------+ |
| Ponto estimado · margem de ±8 m      |
| [Ver no mapa] [Corrigir ponto]       |
| Secretaria: Obras · Equipe 2         |
| Prioridade 57  [Por que 57?]         |
| ▸ Passagens (3)                      |
| ▸ Histórico (5)                      |
+--------------------------------------+
| [Conferir reparo e encerrar]         |
+--------------------------------------+
```

### 2.7 Lista do dia — 1440 px

```
+----------------------------------------------------------------------------------------------------------+
| Lista do dia · 22/12/2026      Secretaria (Todas ▾)                                    [Ver no mapa]     |
+-----+-----------+----------+----------------------------+----------------+------------------------------+
| Pri | Tipo      | Situação | Local (ponto estimado)     | Responsável    | Por que está aqui             |
+-----+-----------+----------+----------------------------+----------------+------------------------------+
| 81  | Buraco    | Atribuída| -23,5511 / -46,6340 (±6 m) | Equipe 2       | gravidade alta, 9 dias        |
| 63  | Buraco    | Em atend.| -23,5520 / -46,6352 (±10 m)| Equipe 2       | ponto corrigido, 14 dias      |
| 44  | Entulho   | Confirm. | local da foto (sem margem) | —              | ponto não estimado            |
+-----+-----------+----------+----------------------------+----------------+------------------------------+
| [Carregar mais]                                                                                          |
+----------------------------------------------------------------------------------------------------------+
```

O R1 não oferece endereço; a coluna Local mostra coordenada e margem (lacuna L9).

### 2.8 Lista do dia e visão de campo — 390 px

```
+--------------------------------------+
| ☰  Lista do dia · 22/12       Zé ▾   |
+--------------------------------------+
| 81 · Buraco · Atribuída              |
| ponto estimado ±6 m · gravidade alta |
| [Abrir]              [Ver no mapa]   |
+--------------------------------------+
| 63 · Buraco · Em atendimento         |
| ponto corrigido ±10 m · 14 dias      |
| [Abrir]              [Ver no mapa]   |
+--------------------------------------+
| [Carregar mais]                      |
+--------------------------------------+
```

Para field_operator a lista traz só as ocorrências atribuídas (R1 §5); a ficha mostra apenas [Iniciar atendimento] e [Informar reparo]. Não há traçado de rota (roteirização fica fora do MVP).

## 3. Estados das telas

| Tela | Carregando | Vazio | Erro (5xx, 429, rede) | Sem permissão | 409 de concorrência |
|---|---|---|---|---|---|
| Acesso | botão desabilitado com "Entrando…" | — | "Não foi possível entrar agora. Tente de novo." | sem segundo fator ou sem vínculo ativo: "Seu acesso exige segundo fator" / "Você não tem acesso a nenhum município" | — |
| Mapa | mapa base visível, faixa "Carregando ocorrências…" | "Nenhuma ocorrência nesta área com estes filtros." + [Limpar filtros] | faixa no topo com [Tentar de novo]; pontos já carregados permanecem | tela inteira "Seu perfil não dá acesso a esta área" | só na ficha lateral (ver Ficha) |
| Fila de revisão | esqueleto do item | "Nada a revisar agora." | [Tentar de novo]; o motivo digitado é mantido | idem Mapa; auditor vê a fila sem botões de decisão | aviso no item; o item é recarregado antes de qualquer nova ação |
| Ficha | esqueleto; foto com espaço reservado | "Sem histórico" não ocorre (sempre há v1) | erro por bloco: foto, histórico e dados falham separadamente | 404 do R1: "Ocorrência não encontrada ou fora do seu acesso" (a API não distingue) | ver abaixo |
| Lista do dia | linhas-esqueleto | "Nenhuma ocorrência para hoje." | [Tentar de novo] | idem Mapa | — |
| Cobertura | cartões-esqueleto | "Sem turnos no período." Nunca mostrar zero como se fosse medição | [Tentar de novo] | idem Mapa | — |
| Exportação | "Preparando arquivo…" | "Nenhuma ocorrência com estes filtros. Nada a exportar." | "A exportação falhou. Nada foi baixado." | botão ausente para quem não pode; 403 mostra mensagem | — |

Regras comuns:

- **409:** ao receber 409 em `POST /v1/occurrences/{id}/events`, a interface (1) não reenvia sozinha, (2) busca de novo `GET /v1/occurrences/{id}`, (3) mostra "Esta ocorrência foi alterada por outra pessoa enquanto você trabalhava. Atualizamos os dados. Confira a situação atual e repita a ação se ainda fizer sentido.", (4) mantém o motivo digitado, (5) recalcula os botões pela nova situação. Uma nova tentativa da pessoa usa novo `request_id` e a nova `expected_version`. Reenvio automático por falha de rede usa o mesmo `request_id` (idempotência do R1 §3).
- **Token expirado (401):** guarda o motivo digitado só em memória da aba, leva ao acesso e volta para o mesmo endereço. Filtros e ocorrência aberta ficam no endereço da página, sem coordenadas pessoais nem tokens.
- **Atualizar a página no meio:** nada é reenviado; a tela relê o registro e mostra a situação gravada.
- **Foto tratada:** a URL vale 60 s (R1 §3). É pedida quando a foto vai aparecer; se expirar, pede outra uma vez; não é guardada em armazenamento do navegador nem em log. Foto com anonimização não aprovada: "Imagem indisponível: tratamento de privacidade não concluído."
- **429:** "Muitas tentativas. Aguarde um instante." com nova tentativa manual.

## 4. Matriz de permissões

Base: R1 §5 — municipal_admin (seu município), reviewer (secretaria), field_operator (atribuídas), auditor (somente leitura no tenant). O R1 não traz matriz por ação; "Sim (R1)" e "Não (R1)" decorrem diretamente do texto, o resto é **a decidir** com a proposta do A5 entre parênteses. A interface só esconde botões; quem autoriza é a API.

| Ação | municipal_admin | reviewer | field_operator | auditor |
|---|---|---|---|---|
| Ver mapa, lista e ficha | Sim (R1), todo o município | Sim (R1); só a própria secretaria ou todas: a decidir | Só atribuídas (R1); ver mapa geral: a decidir (não) | Sim (R1), leitura |
| Ver foto tratada | Sim (R1) | Sim, no seu escopo | Só das atribuídas | Sim (R1) |
| Confirmar / descartar candidata | a decidir (sim) | a decidir (sim) | a decidir (não) | Não (R1) |
| Corrigir ponto | a decidir (sim) | a decidir (sim) | a decidir (não) | Não (R1) |
| Atribuir secretaria/responsável | a decidir (sim) | a decidir (sim, na própria secretaria) | a decidir (não) | Não (R1) |
| Iniciar atendimento | a decidir (sim) | a decidir (sim) | a decidir (sim, atribuídas) | Não (R1) |
| Informar reparo | a decidir (sim) | a decidir (sim) | a decidir (sim, atribuídas) | Não (R1) |
| Conferir reparo e encerrar | a decidir (sim) | a decidir (sim) | a decidir (não: quem repara não confere) | Não (R1) |
| Reabrir | a decidir (sim) | a decidir (sim) | a decidir (não) | Não (R1) |
| Unir / separar | a decidir | a decidir | a decidir (não) | Não (R1) |
| Lista do dia | Sim | Sim | Só atribuídas (R1) | Sim, leitura |
| Cobertura | a decidir (sim) | a decidir | a decidir (não) | Sim, leitura |
| Exportar CSV | Sim (R1 §3 "gestor", ver I4) | Não (R1 §3) | Não (R1 §3) | Sim (R1 §3) |

## 5. Tela → endpoint (R1 §3) e lacunas do contrato

| Tela | Endpoints v1 usados |
|---|---|
| Acesso | nenhum da tabela; Supabase Auth com AAL2 (R1 §5) |
| Mapa | `GET /v1/occurrences?bbox=&status=&department=&limit=&cursor=`; ficha lateral: `GET /v1/occurrences/{id}` e `GET /v1/occurrences/{id}/evidence/{photo_id}` |
| Fila de revisão | `GET /v1/occurrences?status=candidate&department=`; `GET /v1/occurrences/{id}`; evidência; `POST /v1/occurrences/{id}/events` |
| Ficha | `GET /v1/occurrences/{id}` (observações e histórico paginado); evidência por foto; `POST …/events` |
| Lista do dia e visão de campo | `GET /v1/day-list`; ficha como acima |
| Cobertura | `GET /v1/coverage` |
| Exportação | `GET /v1/exports/occurrences.csv` |

`/v1/device/*`, `/v1/shifts*`, `POST /v1/photos`, `GET /v1/photos/{id}/status`, `/healthz` e `/readyz` não são usados pelo painel.

Lacunas (para o A2 e o integrador):

- **L1. Sessão.** Falta um endpoint que diga município, papel e secretaria do usuário. Sem ele a interface não sabe quais botões mostrar, e não pode confiar em `user_metadata` (R1 §5).
- **L2. Secretarias e responsáveis.** Falta listar `departments` e os possíveis responsáveis para os filtros e para "atribuir". `assigned_to` é pessoa, equipe ou secretaria?
- **L3. Corpo das respostas.** O R1 define rotas, não os campos de resposta de ocorrência, observação, evento, cobertura e lista do dia. Os mocks do §6 são proposta.
- **L4. Ações que faltam.** A lista de ações (confirmar, corrigir, atribuir, reportar_reparo, verificar, reabrir, unir, separar) não tem ação para `rejected` nem para `in_progress`, nem "pedir retorno" (R1 §4). Falta também o payload de cada ação e em quais o motivo é obrigatório.
- **L5. Ações permitidas.** Seria melhor a ficha trazer a lista de ações permitidas para aquele usuário e situação, em vez de a interface duplicar a máquina de estados.
- **L6. Filtros.** `GET /v1/occurrences` não filtra por tipo, responsável nem aceita vários status; não há total nem indicação de "há mais" além do cursor. A fila de revisão não tem ordenação definida.
- **L7. Origem do ponto.** A ocorrência precisa informar se `estimate_point` é estimativa calibrada, posição do veículo (R1 §4, fallback) ou correção manual, e `uncertainty_m` pode ser nulo. `occurrences` não tem esse campo; `PositionEstimate.method` existe só no contrato interno.
- **L8. Área marcada na foto.** Para mostrar o que o detector viu, a observação precisa trazer `bbox` e `confidence`. Miniaturas não existem; por isso listas e mapa ficam sem foto.
- **L9. Endereço.** Não há logradouro nem referência textual. A equipe de campo recebe coordenada e margem.
- **L10. Evidência do reparo.** O fluxo §2 item 7 diz que o usuário "insere evidência", mas `POST /v1/photos` é só de aparelho cadastrado. Não há caminho para a equipe enviar foto do reparo, e essa foto também teria de passar pela anonimização (R3). Sem definição, "Informar reparo" leva só texto.
- **L11. Candidato a verificação de reparo.** Falta como a API sinaliza que existe uma passagem posterior apta (R1 §4) e qual par antes/depois mostrar.
- **L12. `day-list` e `coverage`.** Sem parâmetros (data, secretaria, período, rota, cursor). "Proximidade configurada" é proximidade de quê? Cobertura precisa distinguir trecho percorrido de trecho sem captura (R1.1 §2).
- **L13. CSV.** Faltam os filtros aceitos e as colunas. A interface precisa saber o limite de linhas para avisar.
- **L14. Mapa base.** Provedor de tiles autorizado e atribuição (R1 §5) ainda indefinidos.

## 6. Dados de mock — SINTÉTICO

Tudo abaixo é inventado para desenhar telas e escrever testes. Não é medição, não representa cidade real e não pode aparecer em ambiente real. Os nomes de campo seguem as tabelas do R1 §3; o formato das respostas é proposta (L3). Os valores `buraco`/`entulho`, `iniciar_atendimento`, `rejeitar`, `position_source` e `link_type` são marcadores provisórios. Não há `raw_key` nem qualquer referência à foto original.

Sessão (depende de L1), dois municípios para os testes de isolamento:

```json
{
  "_sintetico": true,
  "sessions": [
    {"user_id": "0a6d1c1e-1111-4a11-8a11-000000000001", "display_name": "Ana R. (sintética)", "tenant_id": "aaaaaaaa-0000-4000-8000-00000000000a", "tenant_name": "Município Sintético A", "role": "reviewer", "department_id": "d0000000-0000-4000-8000-0000000000a1", "aal": "aal2"},
    {"user_id": "0a6d1c1e-2222-4a22-8a22-000000000002", "display_name": "Zé M. (sintético)", "tenant_id": "aaaaaaaa-0000-4000-8000-00000000000a", "tenant_name": "Município Sintético A", "role": "field_operator", "department_id": "d0000000-0000-4000-8000-0000000000a1", "aal": "aal2"},
    {"user_id": "0a6d1c1e-3333-4a33-8a33-000000000003", "display_name": "Bia T. (sintética)", "tenant_id": "bbbbbbbb-0000-4000-8000-00000000000b", "tenant_name": "Município Sintético B", "role": "municipal_admin", "department_id": null, "aal": "aal2"}
  ]
}
```

Lista de ocorrências do Município A, uma por estado do R1 §2:

```json
{
  "_sintetico": true,
  "items": [
    {"id": "3f1c0000-0000-4000-8000-000000000001", "type": "buraco", "status": "candidate", "estimate_point": {"lat": -23.5512, "lon": -46.6341}, "uncertainty_m": 8.0, "position_source": "estimated", "priority": 40, "department_id": null, "assigned_to": null, "version": 1, "first_seen_at": "2026-12-19T13:02:11Z", "last_seen_at": "2026-12-19T13:02:11Z"},
    {"id": "3f1c0000-0000-4000-8000-000000000002", "type": "entulho", "status": "confirmed", "estimate_point": {"lat": -23.5498, "lon": -46.632}, "uncertainty_m": null, "position_source": "capture_point", "priority": 44, "department_id": "d0000000-0000-4000-8000-0000000000a2", "assigned_to": null, "version": 2, "first_seen_at": "2026-12-15T11:40:00Z", "last_seen_at": "2026-12-15T11:40:00Z"},
    {"id": "3f1c0000-0000-4000-8000-000000000003", "type": "buraco", "status": "assigned", "estimate_point": {"lat": -23.5511, "lon": -46.634}, "uncertainty_m": 6.0, "position_source": "estimated", "priority": 81, "department_id": "d0000000-0000-4000-8000-0000000000a1", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002", "version": 3, "first_seen_at": "2026-12-13T09:15:30Z", "last_seen_at": "2026-12-20T09:20:05Z"},
    {"id": "3f1c0000-0000-4000-8000-000000000004", "type": "buraco", "status": "in_progress", "estimate_point": {"lat": -23.552, "lon": -46.6352}, "uncertainty_m": 10.5, "position_source": "manual", "priority": 63, "department_id": "d0000000-0000-4000-8000-0000000000a1", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002", "version": 5, "first_seen_at": "2026-12-08T10:00:00Z", "last_seen_at": "2026-12-16T10:03:00Z"},
    {"id": "3f1c0000-0000-4000-8000-000000000005", "type": "buraco", "status": "repair_reported", "estimate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 8.0, "position_source": "estimated", "priority": 57, "department_id": "d0000000-0000-4000-8000-0000000000a1", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002", "version": 5, "first_seen_at": "2026-12-07T14:25:10Z", "last_seen_at": "2026-12-21T10:02:00Z"},
    {"id": "3f1c0000-0000-4000-8000-000000000006", "type": "entulho", "status": "verified_closed", "estimate_point": {"lat": -23.5489, "lon": -46.6311}, "uncertainty_m": 12.0, "position_source": "estimated", "priority": 30, "department_id": "d0000000-0000-4000-8000-0000000000a2", "assigned_to": null, "version": 6, "first_seen_at": "2026-12-01T08:30:00Z", "last_seen_at": "2026-12-18T08:31:00Z"},
    {"id": "3f1c0000-0000-4000-8000-000000000007", "type": "buraco", "status": "rejected", "estimate_point": {"lat": -23.553, "lon": -46.636}, "uncertainty_m": 7.5, "position_source": "estimated", "priority": 22, "department_id": null, "assigned_to": null, "version": 2, "first_seen_at": "2026-12-10T15:45:00Z", "last_seen_at": "2026-12-10T15:45:00Z"},
    {"id": "3f1c0000-0000-4000-8000-000000000008", "type": "buraco", "status": "reopened", "estimate_point": {"lat": -23.5475, "lon": -46.63}, "uncertainty_m": 9.0, "position_source": "estimated", "priority": 70, "department_id": "d0000000-0000-4000-8000-0000000000a1", "assigned_to": null, "version": 7, "first_seen_at": "2026-11-20T12:00:00Z", "last_seen_at": "2026-12-21T12:05:00Z"}
  ],
  "next_cursor": null
}
```

Ficha da ocorrência `…0005` (a do wireframe 2.5). Prioridade 57 = 35×0,8 + 20×0,5 + 15×0,5 (sem dado, neutro) + 20×0,4 + 10×0,33, arredondado; o valor neutro 0,5 é suposição (P5):

```json
{
  "_sintetico": true, "id": "3f1c0000-0000-4000-8000-000000000005", "type": "buraco", "status": "repair_reported",
  "version": 5, "estimate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 8.0, "position_source": "estimated",
  "department_id": "d0000000-0000-4000-8000-0000000000a1", "assigned_to": "0a6d1c1e-2222-4a22-8a22-000000000002", "priority": 57, "priority_version": "v1",
  "priority_factors": {"gravidade": 0.8, "classe_via": 0.5, "proximidade_equipamento": null, "idade": 0.4, "reincidencia": 0.33},
  "first_seen_at": "2026-12-07T14:25:10Z", "last_seen_at": "2026-12-21T10:02:00Z",
  "observations": [
    {"photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7a", "captured_at": "2026-12-07T14:25:10.123Z", "link_type": "detection", "class_code": "buraco", "confidence": 0.82, "bbox": {"x_min": 0.41, "y_min": 0.62, "x_max": 0.58, "y_max": 0.79}, "heading_deg": 125.0},
    {"photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7b", "captured_at": "2026-12-12T09:10:44.500Z", "link_type": "detection", "class_code": "buraco", "confidence": 0.77, "bbox": {"x_min": 0.38, "y_min": 0.6, "x_max": 0.55, "y_max": 0.76}, "heading_deg": 127.5},
    {"photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7c", "captured_at": "2026-12-21T10:02:00.250Z", "link_type": "post_repair_pass", "class_code": null, "confidence": null, "bbox": null, "heading_deg": 124.0}
  ],
  "history": {
    "items": [
      {"version": 5, "event_type": "reportar_reparo", "actor": "Zé M. (sintético)", "reason": "tapa-buraco executado", "timestamp": "2026-12-21T08:40:00Z"},
      {"version": 4, "event_type": "iniciar_atendimento", "actor": "Zé M. (sintético)", "reason": null, "timestamp": "2026-12-18T07:55:00Z"},
      {"version": 3, "event_type": "atribuir", "actor": "Ana R. (sintética)", "reason": null, "timestamp": "2026-12-15T10:12:00Z"},
      {"version": 2, "event_type": "confirmar", "actor": "Ana R. (sintética)", "reason": null, "timestamp": "2026-12-14T16:03:00Z"},
      {"version": 1, "event_type": "candidata_criada", "actor": "sistema", "reason": null, "timestamp": "2026-12-07T14:31:00Z"}
    ],
    "next_cursor": null
  }
}
```

Outras respostas: ocorrência do Município B na mesma posição de uma do A (nunca pode aparecer para usuário do A); evidência, só a tratada, com URL de 60 s em domínio reservado `.invalid`; evento humano com versão desatualizada e o 409 correspondente (erro no formato do R1 §3).

```json
{
  "_sintetico": true,
  "tenant_b_occurrences": {"items": [
    {"id": "9b2e0000-0000-4000-8000-000000000001", "type": "buraco", "status": "candidate", "estimate_point": {"lat": -23.5505, "lon": -46.6333}, "uncertainty_m": 8.0, "position_source": "estimated", "priority": 50, "department_id": null, "assigned_to": null, "version": 1, "first_seen_at": "2026-12-20T14:00:00Z", "last_seen_at": "2026-12-20T14:00:00Z"}
  ], "next_cursor": null},
  "evidence": {"photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7a", "redacted_url": "https://storage.invalid/tratado/objeto-aleatorio?assinatura=SINTETICA", "expires_in_s": 60, "width": 1920, "height": 1080},
  "conflict_request": {"request_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7", "expected_version": 4, "action": "verificar", "reason": "reparo conferido nas fotos", "payload": {"after_photo_id": "ef57df70-5a2c-467f-a5a0-34aba0488e7c"}},
  "conflict_response_status": 409,
  "conflict_response_body": {"code": "version_conflict", "message": "A ocorrência foi alterada. Recarregue e tente novamente.", "request_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7"}
}
```

Lista do dia (wireframe 2.7) e cobertura. Os números de cobertura só preenchem o layout; `null` vira "sem dado" na tela, nunca zero.

```json
{
  "_sintetico": true,
  "day_list": {"date": "2026-12-22", "department_id": null, "next_cursor": null, "items": [
    {"occurrence_id": "3f1c0000-0000-4000-8000-000000000003", "type": "buraco", "status": "assigned", "priority": 81, "estimate_point": {"lat": -23.5511, "lon": -46.634}, "uncertainty_m": 6.0, "reason": "gravidade alta, 9 dias"},
    {"occurrence_id": "3f1c0000-0000-4000-8000-000000000004", "type": "buraco", "status": "in_progress", "priority": 63, "estimate_point": {"lat": -23.552, "lon": -46.6352}, "uncertainty_m": 10.5, "reason": "ponto corrigido, 14 dias"},
    {"occurrence_id": "3f1c0000-0000-4000-8000-000000000002", "type": "entulho", "status": "confirmed", "priority": 44, "estimate_point": {"lat": -23.5498, "lon": -46.632}, "uncertainty_m": null, "reason": "ponto não estimado"}
  ]},
  "coverage": {"period": {"from": "2026-12-15", "to": "2026-12-21"}, "shifts": [{"shift_id": "e7ad652a-2197-48c3-ac65-7d91d5ce6911", "started_at": "2026-12-21T09:00:00Z", "ended_at": "2026-12-21T12:30:00Z", "photos_accepted": 100, "photos_discarded": 10, "discard_reasons": {"precisao_gps": 6, "velocidade": 4}, "distance_km": null}]}
}
```

## 7. Textos da interface (pt-BR)

Situações: candidate → **A revisar**; confirmed → **Confirmada**; assigned → **Atribuída**; in_progress → **Em atendimento**; repair_reported → **Reparo informado**; verified_closed → **Encerrada (reparo conferido)**; rejected → **Descartada**; reopened → **Reaberta**. Tipos: **Buraco**, **Entulho / descarte irregular**. Não usar "ordem de serviço" enquanto o termo não for decidido (I8).

Ações: Confirmar · Descartar · Corrigir ponto · Atribuir · Iniciar atendimento · Informar reparo · Conferir reparo e encerrar · Pedir retorno da equipe · Reabrir · Exportar CSV · Tentar de novo · Carregar mais.

Ponto estimado e margem, em linguagem de secretaria de obras:

| Situação | Texto |
|---|---|
| Ponto estimado com margem | "Ponto estimado · margem de ±8 m. O local foi calculado a partir da foto e do GPS do veículo. O problema deve estar dentro do círculo. Confira no local." |
| Sem estimativa (posição do veículo) | "Local da foto, não do problema. O sistema não conseguiu calcular o ponto. O problema está à frente ou ao lado de onde o veículo passou. Se souber o lugar certo, corrija o ponto." |
| Ponto corrigido por pessoa | "Ponto corrigido por Ana R. em 15/12/2026." |
| Ao corrigir | "Arraste o marcador até o local do problema e escreva o motivo. O ponto anterior fica guardado no histórico." |
| Aviso fixo na ficha | "O ponto serve para achar o local. Não serve para medir tamanho nem profundidade." |

A frase "deve estar dentro do círculo" depende do que `uncertainty_m` significa (P4). Nunca escrever "localização exata".

Outros textos: "Sugestão do sistema. A decisão é sua." · "Passagem posterior sem detecção na mesma área. Isso não fecha a ocorrência: compare as fotos e decida." · "Imagem tratada: rostos e placas foram ocultados." · "Dados de demonstração (sintéticos)" em faixa fixa sempre que o painel usar mocks · "Esta exportação fica registrada em seu nome." · "Sua sessão expirou. Entre de novo para continuar." · Prioridade: "Prioridade 57 de 100. Serve para ordenar o atendimento. Não é base para multa nem sanção."

## 8. Acessibilidade (alvo WCAG 2.1 AA)

- [ ] Tudo o que o mapa permite também é possível sem ele: a lista equivalente traz os mesmos itens e filtros.
- [ ] Ordem de tabulação segue a leitura; nenhum bloqueio de foco; Esc fecha ficha lateral, folha inferior e diálogos e devolve o foco a quem abriu.
- [ ] Corrigir ponto funciona por teclado (setas movem o marcador; passo informado em metros) e aceita digitar coordenada.
- [ ] Foco sempre visível, com contraste de 3:1 contra o fundo; ao trocar de item na fila o foco vai para o título do item.
- [ ] Texto 4,5:1; ícones e bordas de controle 3:1; situação e tipo nunca só por cor (forma do marcador + rótulo); tema claro legível ao sol, texto base de 16 px.
- [ ] Alvos de toque de pelo menos 44×44 px (48 px na barra de ações do celular), com 8 px entre eles; nada depende de gesto de arrastar sem alternativa.
- [ ] Sem atalhos de tecla única.
- [ ] Mensagens de carregamento, erro, 409 e sucesso anunciadas em região viva; erros de formulário ligados ao campo.
- [ ] Fotos com texto alternativo descritivo ("Foto tratada da passagem de 12/12/2026, buraco marcado"); antes/depois identificados por texto.
- [ ] Zoom de 200% e largura de 320 px sem rolagem horizontal fora do mapa; respeita "reduzir movimento".
- [ ] Idioma da página `pt-BR`; datas `dd/mm/aaaa hh:mm` no fuso do município; números com vírgula decimal.

## 9. Cenários Playwright para o T07 (especificação)

Todos rodam em 390 px e 1440 px, contra mock da OpenAPI, com os dados do §6.

1. **Acesso:** sem segundo fator não entra; com segundo fator chega ao mapa do próprio município.
2. **Dois tenants:** usuário do A não vê a ocorrência `9b2e…` do B no mapa, na lista, na lista do dia nem no CSV; abrir o endereço direto da ficha do B mostra "não encontrada"; nenhuma requisição traz `tenant_id` enviado pelo cliente.
3. **Fluxo completo:** reviewer confirma candidata, corrige o ponto, atribui; field_operator inicia e informa reparo; reviewer compara antes/depois e encerra; depois reabre. O histórico mostra cada passo com autor e versão.
4. **Persistência:** após recarregar, situação, histórico e ponto corrigido continuam iguais.
5. **Refresh no meio:** recarregar com o formulário de motivo aberto e logo após enviar; nenhum evento duplicado, a tela mostra a situação gravada.
6. **409:** duas sessões na mesma ocorrência; a segunda recebe o aviso, vê o registro recarregado, mantém o motivo e não reenvia sozinha.
7. **Token expirado:** 401 durante leitura e durante envio; volta ao mesmo endereço após novo acesso; nada gravado em dobro.
8. **Papéis:** auditor não vê botões de alteração e a API simulada recusa tentativa direta; field_operator só vê atribuídas; reviewer não vê Exportar.
9. **Estados:** carregando, vazio, erro 503, 429 e sem permissão em cada tela do §3.
10. **Foto:** nenhuma resposta ou requisição contém chave ou URL de original; URL expirada é pedida de novo uma vez; listas e mapa não disparam requisições de foto; evidência com privacidade não aprovada mostra o aviso.
11. **Paginação:** "Carregar mais" usa o cursor; o mapa nunca pede mais de 200 por chamada.
12. **Exportação:** admin e auditor baixam CSV com os filtros da tela; célula iniciada por `=`, `+`, `-` ou `@` chega neutralizada.
13. **Teclado e foco:** fluxo 3 inteiro sem mouse; foco visível em cada passo; Esc devolve o foco.
14. **Contraste e alvos:** verificação automática de contraste e de tamanho mínimo dos alvos nas telas principais.
15. **Faixa de dados sintéticos:** visível em todas as telas quando o painel usa mocks.

## 10. Perguntas abertas e inconsistências

Perguntas ao integrador:

- **P1.** O reviewer vê e age só na própria secretaria ou em todo o município? `memberships.department_id` é opcional.
- **P2.** O field_operator precisa de segundo fator no celular, em campo? O R1 §5 exige MFA para todo acesso humano.
- **P3.** Quem pode conferir o reparo e encerrar? A proposta separa quem repara de quem confere.
- **P4.** `uncertainty_m` é raio de qual nível de confiança (P90, 1 sigma)? Disso depende o texto do círculo.
- **P5.** Qual o valor "neutro" de fator de prioridade sem dado, e como a API o sinaliza?
- **P6.** A gravidade é informada pelo revisor ao confirmar (R1 §4)? Com qual escala?
- **P7.** Unir e separar ocorrências entram no T07 ou ficam para depois?
- **P8.** Gestão de usuários e emissão do código de cadastro de aparelho ("emitido por gestor") têm tela no MVP? Não estão no T07.
- **P9.** O R1.1 §4 pede revisão da evidência tratada antes de exibir a usuários operacionais no piloto. Quem revisa e em qual ferramenta? Não há tela para isso no T07.
- **P10.** Mostrar a pontuação do detector como número é desejado, ou confunde? Não há faixas alta/média/baixa definidas.
- **P11.** Custo/km, taxa de revisão e tempo de reparo (R9) aparecem no painel ou só em relatório? `GET /v1/coverage` não os cobre claramente.
- **P12.** O handoff pede ao A5 "turno/saúde do dispositivo quando pertinente". Fica dentro da tela de Cobertura ou fora do MVP?

Inconsistências encontradas:

- **I1.** R1 §3: as ações de evento não incluem como chegar a `rejected` nem a `in_progress`, estados listados no §2 (ver L4).
- **I2.** R1 §2: "rejected leva candidato à revisão encerrada" não diz se uma descartada pode voltar; `reopened` só é descrito a partir de `verified_closed`, e não há transição de saída de `reopened`.
- **I3.** R1 §4 prevê passagem posterior **sem detecção** como evidência de reparo, mas `occurrence_observations` liga ocorrência a `detection_id`; não há como vincular uma foto sem detecção.
- **I4.** R1 §3 usa "gestor" (exportação, cadastro de aparelho), papel que não existe no §5. Presume-se municipal_admin.
- **I5.** R1 §2 item 7 e T07 falam em o usuário inserir evidência de reparo; o contrato não tem envio de foto por usuário (L10).
- **I6.** Ações em português (confirmar, atribuir…) e estados em inglês (confirmed, assigned…); o R1 §4 usa `reported_repair_at`, campo que não está na tabela `occurrences`.
- **I7.** R1 §3 devolve 404 para objeto fora do escopo; a interface não consegue distinguir "não existe" de "sem permissão".
- **I8.** O R1.1 §2 desenha "Ordem de serviço" como etapa; o R1 não tem essa entidade, a ocorrência atribuída cumpre o papel.
- **I9.** `day-list` promete "ordenação por proximidade", enquanto roteirização fica fora do MVP; falta o limite entre as duas coisas.
