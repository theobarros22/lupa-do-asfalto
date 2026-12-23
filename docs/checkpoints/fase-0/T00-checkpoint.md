# Checkpoint T00, fase 0

- **Data:** 2026-12-22
- **Responsável:** integrador
- **Commit base:** bad80f6 (`main`)
- **Branch de integração:** `t00/preparacao`

## 1. Gate 0

| Campo | Registro |
| --- | --- |
| Status | **PENDENTE** |
| Responsável | Theo |
| Decisão | Nenhuma. Não há aprovação comercial nem autorização expressa de prova técnica. |
| Evidência | Nenhuma carta, contrato, entrevista ou parecer existe no repositório. Detalhe por critério em [registro comercial](../../protocols/t00/integrador-registro-comercial-e-guia-de-entrevistas.md). |

O T01 não foi iniciado. Ele depende do Gate 0 cumprido ou de autorização expressa do Theo para uma prova técnica limitada a fixtures sintéticas e coletas legitimamente autorizadas.

## 2. Estado encontrado

- Repositório em `main`, commit bad80f6, árvore limpa.
- Conteúdo: README, plano R1, complemento R1.1 e handoff. Nenhum código, modelo, teste ou checkpoint.
- Não existe `AGENTS.md`.

## 3. O que o T00 entregou

Somente especificação. Nenhum código de produto.

| Agente | Branch | Commit | Arquivos |
| --- | --- | --- | --- |
| A1 Android | `t00/a1-android-campo` | 144fc10 | `docs/protocols/t00/a1-kit-e-matriz-de-ensaio.md` |
| A2 API e dados | `t00/a2-api-dados` | 90f3cee | `docs/protocols/t00/a2-openapi-v1-proposta.yaml`, `a2-schema-e-migrations-proposta.md` |
| A3 Visão computacional | `t00/a3-visao-computacional` | 441aeb5 | `docs/protocols/t00/a3-taxonomia-licencas-benchmark.md`, `docs/reports/t00/a3-inventario-artefatos-publicados.md` |
| A4 Geodados | `t00/a4-geodados-fluxo` | 7f63948 | `docs/protocols/t00/a4-casos-geoespaciais-e-prioridade.md` |
| A5 Painel | `t00/a5-painel-ux` | 2b9676e | `docs/protocols/t00/a5-wireframes-e-mocks.md` |
| A6 Segurança e QA | `t00/a6-seguranca-qa` | ea8de76 | `docs/protocols/t00/a6-matriz-de-ameacas.md`, `a6-plano-de-ci-e-isolamento.md` |
| Integrador | `t00/preparacao` | 94d21e2 e seguintes | ADR-0001, registro comercial e guia de entrevistas, modelo de custo, revisão cruzada, este checkpoint |

## 4. Itens do T00 no R1

| Item do R1 | Situação |
| --- | --- |
| Registrar no checkpoint o Gate 0 | Feito (seção 1). |
| Planejar kit e rotas de captura sob regras de privacidade | Kit e matriz de ensaio especificados (A1). Rotas reais dependem de município. |
| Conferir dados próprios, equipamento, armazenamento, interesse do município e preço de contratos comparáveis | **Aberto.** Depende de ação do Theo: PNCP, entrevistas, cotações. |
| Checklist e guia de entrevistas | Feito. |
| Cálculo unitário por veículo e km | Modelo feito, sem nenhum dado medido. |
| Aceite de passagem à fase 1 | **Aberto.** |

**O T00 não está concluído.** A parte de engenharia que cabia aos agentes está entregue. A parte comercial e documental não começou.

## 5. Evidências

- YAML do A2 validado com `openapi-spec-validator` 0.9.0 pelo agente, pelo revisor e pelo integrador: válido. As 15 rotas do R1 §3 estão presentes, sem faltar nem sobrar.
- Distâncias do A1 e do A4 recalculadas de forma independente pelo revisor e pelo integrador: conferem.
- Aritmética do R1 §10 recalculada: confere.
- Revisão cruzada independente: [relatório](../../reports/t00/revisao-cruzada-t00.md). Todas as entregas aprovadas com ressalvas; 10 defeitos importantes e 20 menores abertos nos agentes; 21 divergências entre agentes a decidir.
- Fontes externas: cada documento registra URL, data da consulta e se a página foi aberta. Várias respostas vieram de cópia armazenada da ferramenta, com data anterior a 2026-12-22.

## 6. Ambiente e desvios em relação ao handoff

- Trabalho feito em clone na nuvem (`/home/claude/lupa-do-asfalto`), e não em `E:/PROJETOS/lupa-do-asfalto`, que não estava conectado à sessão. O checkout local não foi lido nem alterado.
- Graphify e RTK não estavam instalados no ambiente e não foram executados. O repositório só tinha quatro arquivos de texto. O R1 prevê gerar o grafo no bootstrap do T01.
- Isolamento dos agentes por `git worktree`, uma branch por agente.
- As branches foram integradas em `t00/preparacao` durante a revisão cruzada, e não depois. Os arquivos integrados são idênticos aos revisados.
- A entrega do A3 terminou depois do início da revisão cruzada e não passou pelo revisor independente.
- Nenhum peso, dataset ou imagem de rua foi baixado. Nenhum script de terceiros foi executado.

## 7. Falhas e pendências

- A3 não conseguiu confirmar a licença do RDD2022 no Figshare, nem as licenças dos pesos pré-treinados de RT-DETR e YOLOX.
- Os defeitos apontados pela revisão nos documentos dos agentes não foram corrigidos: dependem de decisões do integrador sobre as 21 divergências.
- O registro do contrato de Batatais citado no R1 não foi conferido.

## 8. Decisões pendentes do Theo

1. Autorizar ou não a prova técnica antes do Gate 0, limitada a fixtures sintéticas.
2. Licença do detector: licença comercial da Ultralytics ou detector de licença permissiva.
3. Banco no Supabase gerenciado ou PostgreSQL próprio.
4. Idioma dos códigos de contrato: português ou inglês.
5. Evidência de reparo no MVP: só nova passagem do veículo ou também foto enviada pela equipe.
6. Hardware de referência da bancada e orçamento de GPU.

## 9. Comando de retomada

```
git fetch origin
git switch main
git pull --ff-only
```

Próximo passo do integrador, depois da resposta do Theo ao item 8.1: registrar em ADR as decisões das 21 divergências, mandar os agentes corrigirem os defeitos abertos e, se houver autorização, abrir o T01.

## 10. Base de avaliação R1.2, recebida durante o T00

Em 2026-12-22, às 22:07, o Theo publicou em `main` o commit b474da7, com `benchmarks/reference/`. O integrador mesclou sem alterar e conferiu depois, com script próprio (biblioteca padrão do Python).

**Conferido e correto:** 116 entradas no catálogo; 44 arquivos arquivados com tamanho e SHA-256 iguais aos do catálogo; 39 gráficos; 206 épocas em cinco históricos; métricas da última época iguais às dos CSVs; 18 pares visuais; dez casos sintéticos com TP 3, FP 5, FN 4 e TN por imagem 1.

A conferência de hash prova que os arquivos batem com o catálogo do próprio repositório. Não foi refeita a comparação com os originais no Hugging Face.

**Ressalvas:**

| ID | Sev. | Achado | Correção |
| --- | --- | --- | --- |
| R12-1 | importante | Os dez casos não testam os limiares. O IoU entre alvo e previsão é no máximo 0,02 ou no mínimo 0,81, então um avaliador com limiar de IoU errado (0,1 ou 0,8, por exemplo) passa em todos. No score, qualquer limiar entre 0,39 e 0,64 também passa. | Acrescentar casos com IoU logo abaixo, igual e logo acima de 0,50, e com score igual a 0,40. |
| R12-2 | importante | Os 39 gráficos e quatro dos cinco CSVs foram copiados com base na licença MIT do card, que o inventário do A3 marca como divergente. | Incluir no parecer jurídico. Manter o repositório privado até lá. |
| R12-3 | menor | Faltam casos de classe errada e de classe sem previsões, previstos no protocolo do A3 (§3.4). | Acrescentar no T01. |
| R12-4 | menor | No card nsr, o tamanho do YOLOv8n (23,36 MB) coincide com o peso da execução abandonada na época 3, e o mAP50 (0,3936) com o da execução de 50 épocas. O card parece misturar duas execuções. | Não usar essa linha como baseline. |
| R12-5 | menor | Os nomes dos cenários sintéticos ("à noite", "remendo", "sombra") são rótulos. Não há imagem, então nada foi testado nessas condições. | Não citar como cobertura desses cenários. |

A base serve para validar o avaliador e como histórico externo. Não mede o desempenho do Lupa do Asfalto.
