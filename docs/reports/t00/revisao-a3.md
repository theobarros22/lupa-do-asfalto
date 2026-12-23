# Revisão independente da entrega do A3

- **Tarefa:** T00, revisão cruzada da visão computacional
- **Data:** 2026-12-22
- **Commit revisado:** e9dce5d
- **Documentos:** [taxonomia, licenças e bancada](../../protocols/t00/a3-taxonomia-licencas-benchmark.md) e [inventário de artefatos](a3-inventario-artefatos-publicados.md)

## 1. Resultado

**Aprovada com ressalvas.** Todos os números de CSV citados pelo A3 conferem com os arquivos locais, e as três fontes de licença reabertas sustentam o que ele afirma. As ressalvas são conclusões que os arquivos locais permitem corrigir, trechos anteriores às decisões do integrador e três pontos ainda abertos (§5). A aprovação vale como planejamento: não libera modelo, dataset nem execução.

## 2. Defeitos

| ID | Severidade | Defeito | Situação |
|---|---|---|---|
| R-01 | Alta | A ordem de bancada punha um modelo com YOLO da Ultralytics em primeiro lugar, contra a decisão do integrador. | Corrigido |
| R-02 | Média | A época de maior mAP50 era a única "melhor época" apresentada. Por mAP50-95, a melhor é a 50 em `yolov10_road` (não 49) e a 24 em `yolov11_road-2` (não 26). O card fica mais perto dessas épocas. | Corrigido |
| R-03 | Média | As 7 classes do modelo 2 eram dadas como não identificadas. Os nomes estão nas figuras arquivadas, entre eles `pothole`. Os índices seguem sem confirmação. | Corrigido |
| R-04 | Média | A associação `val*` ↔ run era dada como desconhecida ou indício fraco. Curvas e hashes dão indício forte: `val` → `yolov8_road-2`, `val-2` → `yolov10_road`, `val-3` → `yolov11_road-2`. | Corrigido |
| R-05 | Média | O A3 não notou que o card do modelo 2 mistura runs: o tamanho do YOLOv8n (23,36 MB) é o do peso de 3 épocas, e as métricas são do run de 50 épocas. | Acrescentado |
| R-06 | Média | O A3 não notou que, no card do modelo 1, a média das classes não fecha com o global (mAP50 0,616 contra 0,629). O 0,782 de buraco fica sem lastro no CSV. | Acrescentado |
| R-07 | Média | A bancada de privacidade precisa de originais com rosto e placa e de auditoria manual. O ADR-0002 apaga o original em até 24 h e não deixa ninguém vê-lo para revisar falha. O protocolo não diz de onde virá esse conjunto. | **Aberto**, integrador |
| R-08 | Média | A fixture ouro (TP 4, FP 1, FN 2) está certa no papel, mas não existe como dado. Os casos locais têm outros totais. | Registrado; criar no T01 ou T04 |
| R-09 | Baixa | Auxiliares e redator alternativo apareciam como decisão em aberto. | Corrigido |
| R-10 | Baixa | A restrição a RF-DETR XL e 2XL não dizia que vale só para detecção. O README põe a segmentação nesses tamanhos sob Apache 2.0. | Corrigido |
| R-11 | Baixa | Afirmava que nenhuma curva foi copiada para o repositório; isso mudou com b474da7. | Corrigido |

## 3. Valores reconferidos

### CSVs

Ordem dos valores: precisão; recall; mAP50; mAP50-95. As épocas são contínuas a partir de 1 e somam 206.

| Arquivo | Épocas | Última época | Maior mAP50 | Maior mAP50-95 | Contra o A3 |
|---|---:|---|---|---|---|
| `vinoth-assets.csv` | 76 | 0,66197; 0,58278; 0,62851; 0,34463 | 76 | 76 | Confere |
| `nsr-yolov8_road.csv` | 3 | 0,2916; 0,16065; 0,12502; 0,05767 | 2: 0,33399; 0,18236; 0,13016; 0,06104 | 2 | Confere |
| `nsr-yolov8_road-2.csv` | 50 | 0,58847; 0,39052; 0,39309; 0,2275 | 49: 0,58286; 0,39646; 0,39383; 0,22948 | 49 | Confere |
| `nsr-yolov10_road.csv` | 50 | 0,5875; 0,35253; 0,36944; 0,21705 | 49: 0,59337; 0,34963; 0,37031; 0,21518 | 50 | Confere; faltava a época 50 |
| `nsr-yolov11_road-2.csv` | 27 | 0,52713; 0,34534; 0,32639; 0,18299 | 26: 0,5077; 0,34813; 0,3361; 0,18921 | 24: 0,50896; 0,35038; 0,334; 0,18996 | Confere; faltava a época 24 |

A parada na época 27, com paciência 3 e melhor mAP50-95 na 24, é coerente com parada antecipada. É inferência, não registro.

### Catálogo e arquivos

- `artifacts.csv` tem 116 entradas. Nos 44 arquivos arquivados, tamanho e SHA-256 conferem.
- Os identificadores remotos também conferem: cinco CSVs pelo hash de blob do Git e 39 PNGs pelo hash do ponteiro LFS reconstruído.
- Todos os tamanhos de CSV, `data.yaml` e figuras citados no inventário constam do catálogo.
- Os pesos e o card (`README.md`) não estão no catálogo. Os tamanhos dos `best.pt` e das exportações batem com o R1.1. Os do `last.pt` de `yolov8_road` e do card, e os identificadores LFS dos pesos, não têm segunda fonte local.

### Leitura das curvas PR (AP50 de buraco)

`yolov8_road-2` 0,602; `yolov10_road` 0,566; `yolov11_road-2` 0,563. São valores do autor, na validação dele. A classe `edge` tem AP50 0,000 nos três e uma única instância na matriz de `yolov8_road-2`, o que puxa a média global para baixo.

### Fixture ouro e casos de contrato

- Precisão 4/(4+1) = 4/5 = 0,8. Recall 4/(4+2) = 2/3. F1 = 8/11 ≈ 0,7273 pelas duas fórmulas. Confere.
- Os 18 casos locais passaram em avaliador escrito para esta revisão, fora do repositório: TP 3, FP 5, FN 4, TN 1 nos dez originais; TP 4, FP 3, FN 3, TN 1 nos oito de limiar.
- A regra de pareamento da §3.2 do A3 é a mesma dos casos.

## 4. Licenças reabertas

Consulta por WebFetch em 2026-12-22. As três páginas abriram, em cópia armazenada.

| Fonte | Data da cópia | O que sustenta | Resultado |
|---|---|---|---|
| [Ultralytics](https://www.ultralytics.com/license) | 2026-12-22 | AGPL-3.0 por padrão também para modelos treinados; Enterprise para uso interno, P&D, SaaS e produto comercial sem abrir o projeto. | Confirma o A3 |
| [RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector) | 2026-12-08 | Imagens sob CC BY-SA 4.0; MIT na barra lateral; nada sobre pesos treinados. Quatro classes, com D40 = Pothole. | Confirma o A3 |
| [RF-DETR](https://github.com/roboflow/rf-detr) | 2026-11-27 | Pacote e detecção Nano, Small, Medium e Large sob Apache 2.0; detecção Atto, Femto, Pico, XL e 2XL sob PML 1.0, no extra `plus`. | Confirma o A3, com a precisão de R-10 |

É o que cada fornecedor declara. O alcance jurídico da AGPL sobre pesos e da CC BY-SA sobre modelos treinados segue pendente de parecer.

## 5. Ressalvas abertas

1. **Integrador:** origem, autorização e retenção do conjunto da bancada de privacidade (R-07).
2. **T01 ou T04:** fixture ouro, caso de precisão indefinida e caso de AP50 com interpolação declarada (R-08).
3. **Theo:** licença do detector. Até lá, os modelos com YOLO da Ultralytics ficam bloqueados.

## 6. Correções aplicadas

**Taxonomia, licenças e bancada**

1. Cabeçalho: ligação para esta revisão e precedência do ADR-0002.
2. §1.1 e §1.3: auxiliares só como marcação de negativo difícil por imagem, sem caixa e fora do contrato.
3. §1.4: nomes das 7 classes do modelo 2; índice 5 só como hipótese.
4. §2.3: modelos com YOLO da Ultralytics bloqueados até decisão do Theo; restrição do RF-DETR limitada à detecção.
5. §2.4 e §3.5: `deface` + detector de placas como candidata, não aprovada.
6. §3.1: ligação para a base local e marcações de negativo difícil no manifesto.
7. §3.4: casos de contrato existentes, totais e lacunas.
8. §3.5: RF-DETR em primeiro, RT-DETR ou YOLOX em segundo, Ultralytics bloqueada; risco de cronograma ajustado.
9. §4: situação dos arquivos externos depois de b474da7.
10. §5: perguntas 1, 2 e 7 respondidas; 4 respondida em parte.

**Inventário**

1. Cabeçalho, §1 e §6: CSVs reconferidos; figuras abertas em parte só na revisão.
2. §2.2: colunas do CSV conferidas; divergência entre classes e global do card.
3. §3 e §4: nomes das 7 classes.
4. §3.1: `labels.jpg` e lotes de treino idênticos nos cinco runs.
5. §3.2: época de maior mAP50-95.
6. §3.3 e §3.4: associação `val*` ↔ run; o que matrizes e curvas permitem ler.
7. §4: épocas mais próximas do card, mistura de runs no card e itens 4 e 5 atualizados.

## 7. Limites

- Foram abertas as seis curvas PR, a matriz bruta de `yolov8_road-2` e a normalizada de `yolov10_road`. As demais figuras só tiveram hash e tamanho conferidos.
- Nenhum peso, dataset ou imagem foi baixado. Nenhum código de terceiros foi executado.
- O acesso direto à API do Hugging Face foi recusado pela rede da sessão. Por isso, os identificadores dos pesos não foram reconferidos.
- O card do modelo 1 foi relido em cópia de 2026-12-09. O card do modelo 2 foi conferido só por `card-metrics.csv`.
- EgoBlur, Figshare, RT-DETR, YOLOX e os redatores alternativos não foram reabertos.
- O WebFetch devolve leitura intermediada da página, não o texto bruto.
