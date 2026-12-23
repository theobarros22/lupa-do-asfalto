# Checkpoint T01, bootstrap e contratos

- **Data:** 2026-12-22
- **Responsável:** integrador
- **Commit base:** 739ec53
- **Branch:** `t01/fundacao`

## 1. Autorização

| Campo | Registro |
| --- | --- |
| Gate 0 | **PENDENTE**. Nada mudou: não há carta, contrato nem entrevista. |
| Autorização do T01 | Expressa, do Theo, em 2026-12-22 às 23:06, em resposta à pergunta do integrador. |
| Limite | Prova técnica antes do Gate 0, só com dados sintéticos, sem imagem de rua, peso de terceiros ou deploy. |

## 2. Aceite do R1

| Critério | Situação |
| --- | --- |
| API inicial em ambiente local | **Cumprido.** 9 das 13 rotas congeladas; as 4 de turno e foto são do T03. |
| Dois tenants isolados em teste | **Cumprido**, em PostgreSQL 16.16 e PostGIS 3.4 reais, no banco e na API. |
| OpenAPI versionada | **Cumprido.** Versão 1.0.0, com digest conferido em teste. |
| Nenhum segredo publicado | **Parcial.** Busca por padrões não achou nada. A varredura do histórico (gitleaks) está no CI e ainda não teve execução confirmada. |
| Storage local segregado | **Adiado para o T03** (ADR-0002 H-05). |

## 3. O que existe

- `api/`: cinco migrations, preparo do servidor, criação de município por comando, rotas de saúde, sessão, secretarias e gestão de aparelhos, com auditoria.
- `docs/protocols/openapi.yaml`: contrato v1. 13 rotas congeladas e 9 provisórias.
- `docs/protocols/fixtures/`: 46 casos de metadados de captura, conferidos contra o contrato e a API. O Android usa os mesmos no T02.
- `pipeline/evaluation/`: contagem de acertos do detector, validada em 18 casos e na fixture ouro (precisão 4/5, recall 2/3).
- `AGENTS.md`, CI, compose e instruções no README.

## 4. Evidências

- 230 testes passam em cerca de 9 s. Nenhum é pulado.
- Sabotagem proposital, em duas rodadas: 17 e 15 alterações de segurança no código. Na primeira, duas escaparam: uma lacuna, já coberta, e uma redundante com outra trava do banco. Na segunda, todas foram pegas.
- `pip-audit`: nenhuma vulnerabilidade conhecida nas dependências em 2026-12-22.
- Roteiro do README executado em banco limpo, sem Docker: preparo, migrations, município, API no ar e downgrade.

## 5. Revisão independente

Sobre o commit 4b8da11. Nenhuma leitura ou escrita entre municípios. Quatro defeitos importantes e nove menores.

| Defeito | Situação |
| --- | --- |
| 80 acessos simultâneos travavam a API por 30 s | Corrigido, com teste de regressão |
| API subia com configuração inválida; segredo curto aparecia no log | Corrigido |
| 11 falhas propositais passavam na suíte | Cobertas |
| CI sem varredura de segredos nem de arquivos proibidos | Acrescentadas |
| Menores: 500 sem formato, corpo ilegível, token malformado, relógio, foto vencida reaprovada, fuso inexistente, BOM, vínculo de papel indevido | Corrigidos |
| Aparelho confirmado durante a paginação pode não aparecer na página | Aceito |

As correções não passaram por segunda revisão independente.

## 6. Não verificado

- GitHub Actions: o workflow foi publicado, mas o resultado não foi visto.
- Compose e imagem `postgis/postgis:16-3.4`: não havia Docker no ambiente. A imagem está fixada por tag, não por digest.
- Windows real. Fim de linha CRLF foi só simulado, pelo revisor.
- Graphify e RTK: não instalados no ambiente. O grafo deve ser gerado na máquina do Theo.
- Carga com servidor real depois da correção; o teste de regressão usa o cliente de testes.

## 7. Pendências

- Papel de backup com `BYPASSRLS` (T08).
- Limite de tentativas em cadastro e token (429 do contrato), antes de qualquer exposição à internet.
- Auditoria só registra ações permitidas; negadas ficam para o T06.
- Decisões do Theo: licença do detector, hospedagem do banco, foto de reparo pela equipe, orçamento de GPU.

## 8. Retomada

```
git pull --ff-only
```

Depois, o roteiro "Rodar localmente" do README.

**Próximo passo:** T03 (envio de fotos, fila e storage privado) e T02 (Android) podem começar em paralelo com dados sintéticos. O aceite do T02 exige aparelho físico e 10 km de rota, o que está **fora da autorização atual**.
