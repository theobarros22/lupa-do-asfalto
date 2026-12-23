# Modelo de custo unitário por veículo e por km

- **Tarefa:** T00 (cálculo unitário pedido no T00 do R1)
- **Agente:** integrador
- **Status:** PROPOSTA, não congelada. **Gate 0 PENDENTE.**
- **Data:** 2026-12-22
- **Commit base:** bad80f6

Este é um modelo de cálculo. **Não contém nenhum custo medido ou cotado.** Os únicos números são a aritmética de volume do [R1 §10](../../superpowers/plans/lupa-do-asfalto-r1.md), reconferida, e o limite legal de dispensa. Toda célula "a medir" ou "a cotar" deve ser preenchida com dado real antes de qualquer conclusão.

## 1. Aritmética de volume reconferida

Cenário de referência do R1: 5 veículos, 80 km por dia, 22 dias por mês, 400 KB por foto. Unidades decimais (1 GB = 10⁹ bytes). As três premissas são ilustrativas e devem ser trocadas pelos valores medidos.

| Grandeza | 20 m | 10 m | 5 m |
| --- | ---: | ---: | ---: |
| Fotos por km | 50 | 100 | 200 |
| Fotos por mês | 440.000 | 880.000 | 1.760.000 |
| Volume gerado por mês | 176 GB | 352 GB | 704 GB |

Outros valores do R1 conferidos:

| Grandeza | Valor |
| --- | ---: |
| Km por mês | 8.800 |
| Volume por veículo por dia, a 20 m | 1,6 GB |
| Volume em quarentena de 24 h, 5 veículos, a 20 m | 8 GB por dia útil |
| Horas de GPU para 440.000 fotos a 10 imagens/s, sem overhead | 12,2 h |
| Horas de GPU para 440.000 fotos a 1 imagem/s, sem overhead | 122,2 h |

Reprodução: os valores acima saem das expressões `veículos × km/dia × dias`, `1000 ÷ espaçamento`, `fotos × 400 kB ÷ 10⁹` e `fotos ÷ (imagens/s × 3600)`. Foram recalculados em 2026-12-22 com um script de rascunho, fora do repositório, e conferem com o R1.

As taxas de 10 e 1 imagem por segundo são exemplos de aritmética do R1, não medição.

## 2. Entradas a preencher

| Entrada | Unidade | Valor | Origem exigida |
| --- | --- | --- | --- |
| Veículos equipados | un. | a definir | Contrato ou piloto |
| Km válidos cobertos por veículo por dia | km | a medir | Registro de turnos (T02) |
| Km rodados por veículo por dia | km | a medir | Registro de turnos (T02) |
| Dias de operação por mês | dias | a medir | Operador |
| Espaçamento de captura | m | a decidir | Bancada 5/10/20 m (T02, T05) |
| Tamanho médio da foto original | KB | a medir | Bancada (T02) |
| Tamanho médio da foto tratada | KB | a medir | Bancada (T04) |
| Imagens por segundo, ponta a ponta | img/s | a medir | Bancada (T04) |
| Preço da hora de GPU | R$/h | a cotar | Provedor |
| Armazenamento | R$/GB-mês | a cotar | Provedor |
| Operações de objeto e tráfego | R$/mês | a cotar | Provedor |
| Banco, API e worker | R$/mês | a cotar | Provedor |
| Tiles de mapa | R$/mês | a cotar | Provedor autorizado para uso comercial |
| Backup e observabilidade | R$/mês | a cotar | Provedor |
| Kit por veículo (aparelho, suporte, energia) | R$ | a cotar | 3 cotações |
| Vida útil do kit | meses | a definir | Garantia e histórico do piloto |
| Taxa de reposição por furto ou quebra | % ao ano | a medir | Piloto (T09) |
| Horas de suporte por veículo por mês | h | a medir | Piloto (T09) |
| Custo da hora de suporte | R$/h | a definir | Theo |
| Rotulagem e revisão | R$/mês | a medir | Bancada (T04) |
| Licenças de software e de modelo | R$/mês | a cotar | Ver matriz de licenças do A3 |

## 3. Fórmulas

As fórmulas de custo mensal, custo por km e custo por ocorrência são do R1 §10. As de amortização, reposição, suporte e margem são acréscimo do integrador, como proposta.

```
custo mensal = banco + API/worker + GPU + storage + operações de objetos
             + egress/tiles + backup/observabilidade + suporte
             + reposição/amortização do kit + rotulagem e licenças proporcionais

amortização do kit por mês = (preço do kit ÷ vida útil em meses) × veículos
reposição do kit por mês   = preço do kit × taxa de reposição anual ÷ 12 × veículos
suporte por mês            = horas de suporte por veículo × custo da hora × veículos

custo por km válido  = custo mensal ÷ km válidos efetivamente cobertos
custo por km rodado  = custo mensal ÷ km rodados
custo por ocorrência confirmada = custo operacional ÷ ocorrências confirmadas e deduplicadas

margem mensal por município = mensalidade − custo mensal atribuível ao município
```

Regras de leitura:

- Informar sempre o denominador. Custo por km válido e custo por km rodado são números diferentes e os dois devem aparecer.
- Separar custo incremental (cresce com o volume) de custo fixo (existe com um cliente só).
- O tempo de venda não entra no custo mensal, mas deve ser registrado à parte. A hipótese do integrador, sem medição, é que ele seja o maior custo.

## 4. Referência de receita

O único limite conhecido é legal, não de mercado.

| Referência | Valor |
| --- | ---: |
| Dispensa por valor em 2026, art. 75, II (por unidade gestora e exercício) | R$ 65.492,11 |
| Equivalente mensal, se o contrato usar o teto inteiro em 12 meses | R$ 5.457,68 |

Ilustração aritmética, não projeção de receita: valor bruto se cada município contratasse no teto da dispensa.

| Municípios | Receita bruta por ano |
| ---: | ---: |
| 2 | R$ 130.984,22 |
| 5 | R$ 327.460,55 |
| 10 | R$ 654.921,10 |

Esses valores são teto de uma modalidade, não previsão de receita. O limite é reajustado a cada ano e depende das hipóteses legais aplicáveis, a confirmar no parecer jurídico.

## 5. Quando este modelo vira relatório

- Depois do T02: preencher km, tamanho de foto e taxa de captura.
- Depois do T04: preencher imagens por segundo e tamanho tratado.
- Depois das cotações: preencher os preços.
- Só então calcular custo por km e comparar com o preço dos contratos levantados no PNCP. Antes disso, qualquer número de custo ou de margem é hipótese.
