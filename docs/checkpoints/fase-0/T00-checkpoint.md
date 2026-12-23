# Checkpoint T00, fase 0

- **Data:** 2026-12-22
- **Responsável:** integrador
- **Commit base:** bad80f6; base R1.2 em b474da7
- **Estado:** especificação de engenharia pronta. T00 **não concluído**: falta a parte comercial.

## 1. Gate 0

| Campo | Registro |
| --- | --- |
| Status | **PENDENTE** |
| Responsável | Theo |
| Decisão | Nenhuma. O handoff recebido em 2026-12-22 repete que a aprovação comercial está pendente e que o ensaio técnico depende de autorização do Theo. |
| Evidência | Nenhuma carta, contrato, entrevista ou parecer no repositório. Ver [registro comercial](../../protocols/t00/integrador-registro-comercial-e-guia-de-entrevistas.md). |

O T01 não foi iniciado.

## 2. Itens do T00 no R1

| Item | Situação |
| --- | --- |
| Registro do Gate 0 | Feito |
| Kit e matriz de ensaio | Especificados. Rotas reais dependem de município |
| Guia de entrevistas | Feito |
| Custo por veículo e km | Modelo feito, sem dado medido |
| Dados próprios, equipamento, interesse de município, contratos comparáveis | **Aberto**, depende do Theo |

## 3. Entregas

| Agente | Documento em `docs/protocols/t00/` | Situação |
| --- | --- | --- |
| A1 Android | `a1-kit-e-matriz-de-ensaio.md` | Corrigido |
| A2 API e dados | `docs/protocols/openapi.yaml` (1.0.0-proposta.2, 22 rotas, 11 ações) e `a2-schema-e-migrations-proposta.md` | Corrigido |
| A3 Visão computacional | `a3-taxonomia-licencas-benchmark.md` e inventário em `docs/reports/t00/` | Revisado e corrigido |
| A4 Geodados | `a4-casos-geoespaciais-e-prioridade.md` | Corrigido |
| A5 Painel | `a5-wireframes-e-mocks.md` | Corrigido |
| A6 Segurança e QA | `a6-matriz-de-ameacas.md` e `a6-plano-de-ci-e-isolamento.md` | Corrigido |
| Integrador | ADR-0001, ADR-0002, modelo de custo, revisões e `benchmarks/contract/` | Feito |

A numeração A1 a A6 é a do R1. No handoff de 2026-12-22, a arquitetura é o Agente 1; IA, 2; Android, 3; backend, 4; frontend, 5; segurança, 6. Geolocalização (A4) fica com backend.

## 4. Evidências

- **Contrato:** YAML válido, 22 rotas. O revisor final conferiu 134 exemplos sem falha.
- **Mocks do painel:** 49 instâncias validadas contra o contrato, sem falha, pelo A5 e pelo revisor.
- **Isolamento:** 92 verificações passaram em PostgreSQL 16.16 e PostGIS 3.4 descartáveis, com 14 tabelas mínimas. O integrador executou de novo, com o mesmo resultado. Prova o desenho, não o produto.
- **Base R1.2:** 44 hashes, 206 épocas, 39 gráficos, 18 pares e dez casos sintéticos conferem com o catálogo do repositório. Os originais no Hugging Face não foram comparados.
- **Avaliador:** os dez casos originais não detectaram nenhum de dez defeitos propositais; os oito novos detectaram nove.
- **Revisões:** [primeira rodada](../../reports/t00/revisao-cruzada-t00.md) e [A3](../../reports/t00/revisao-a3.md). A reanálise final, sobre o commit 2c22734, deu a engenharia como pronta para o T01, com quatro pontos a decidir antes do congelamento. Eles estão decididos no ADR-0002 §10.

Os scripts de verificação são descartáveis e ficaram fora do repositório. O T01 deve recriá-los como testes.

## 5. Pendências técnicas

Vale o ADR-0002 quando um documento divergir dele. Divergências conhecidas, a acertar quando a tarefa correspondente abrir:

| Onde | O que falta | Tarefa |
| --- | --- | --- |
| A2 e YAML | Aplicar G-01 a G-07; papel de backup | T01 |
| A1 | `sem_fix` contra `fix_velho` conforme F-12 | T02 |
| A4 | Aplicar F-04, F-05, F-09 a F-11 e G-06 | T05 |
| A6 | Atualizar situação de lacunas já respondidas pelo YAML; `raw_key` também acessível ao janitor | T01 |
| A2 e A5 | Correção de gravidade, ocorrência esvaziada por `unir`, filtros de revisão e de "sem secretaria" | T06 e T07 |

Riscos que bloqueiam piloto com dado real: conjunto de originais para a bancada de anonimização sem regra de custódia; preservação legal sem função; lacunas altas abertas na matriz do A6.

## 6. Ressalvas da base R1.2

- Os 39 gráficos e quatro dos cinco CSVs vêm de repositório cuja licença MIT é divergente da cadeia Ultralytics. Manter o repositório privado até parecer.
- A linha YOLOv8n do card nsr mistura duas execuções. Não usar como referência.
- "À noite", "remendo" e "sombra" são nomes de cenário, sem imagem. Não contam como cobertura.

## 7. Ambiente

- Trabalho em clone na nuvem, com um worktree por agente. A pasta `E:/PROJETOS/lupa-do-asfalto` foi conferida: estava em b474da7, sem alterações locais.
- `AGENTS.md` não existe no repositório. O R1 prevê criá-lo no T01.
- Graphify e RTK não estão instalados na nuvem e não foram usados.
- Nenhum peso, dataset ou imagem de rua foi baixado. Nenhum script de terceiros foi executado.

## 8. Decisões do Theo

1. Autorizar ou não o T01 como prova técnica antes do Gate 0, só com fixtures sintéticas.
2. Licença do detector: comercial da Ultralytics ou modelo permissivo. Até lá, os modelos YOLO da Ultralytics estão bloqueados e o RF-DETR vem primeiro.
3. Hospedagem do banco: Supabase ou PostgreSQL próprio. Não bloqueia o T01.
4. Foto de reparo enviada pela equipe. Padrão atual: fora da v1.
5. Orçamento de GPU para a bancada (T04).

## 9. Próximo passo

Com autorização: `git pull --ff-only`, aplicar o ADR-0002 §10 ao contrato, congelar as rotas de G-03 e abrir o T01 (estrutura, migrations 0001 a 0005, fixtures, testes de contrato e de isolamento, avaliador com os 18 casos).
