# Inventário dos artefatos publicados dos dois modelos do Hugging Face

- **Tarefa:** T00 (preparação de T04) — R1.1 §3.2, passo 1
- **Agente:** A3 — Visão computacional
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22
- **Commit base:** bad80f6
- **Revisão:** corrigido após a [revisão independente](revisao-a3.md), com os arquivos locais de [benchmarks/reference](../../../benchmarks/reference/README.md)

## 1. Método e limites

- Consulta por WebFetch a páginas públicas, à API de listagem de arquivos do Hugging Face e a arquivos de texto pequenos (`results.csv`, `data.yaml`, `args.yaml`), sempre nas revisões fixadas no R1.1.
- **Nenhum peso, imagem, curva ou figura foi baixado, aberto ou copiado pelo A3.** Os cinco CSVs e 39 gráficos arquivados depois (commit b474da7) foram abertos só na revisão. Para imagens e pesos só foram lidos nome, tamanho e identificador LFS.
- O WebFetch entrega a resposta de um modelo auxiliar sobre o conteúdo, não o arquivo bruto. Os números dos cinco CSVs foram reconferidos na revisão contra os arquivos locais com hash, sem diferença. Cards, YAMLs e pesos continuam lidos só por WebFetch ou metadados.
- Os identificadores SHA-256 citados são os `oid` LFS publicados pelo Hugging Face; não foram recalculados.
- Toda métrica é **reportada pelo autor** ou lida do registro de treino do autor. Nada foi medido pelo Lupa do Asfalto.
- Classificação usada: **REG** reaproveitável como regressão numérica; **QUAL** evidência apenas qualitativa; **INUT** inutilizável.
- Execuções com datasets diferentes não são comparadas como ranking. Os dois modelos usam dados e taxonomias diferentes (5 e 7 classes); nenhuma tabela deste documento ordena um contra o outro.

## 2. Modelo 1 — `vinothvikas1987/pothole-detection-yolov8`

Revisão: `b001687443175e43442f63bef4691c3546629def`. Base: https://huggingface.co/vinothvikas1987/pothole-detection-yolov8/tree/b001687443175e43442f63bef4691c3546629def

Licença declarada no card para todo o repositório: Apache-2.0 (declarada pelo autor; divergente da cadeia Ultralytics e do possível dataset de origem — ver matriz de licenças). Um único run, sem identificação de split de validação ou teste nos arquivos.

### 2.1 Artefatos

| Caminho | Formato e tamanho | Permite concluir | NÃO permite concluir | Classe |
|---|---|---|---|---|
| `assets/results.csv` | CSV, 13.442 bytes, 76 linhas de dados | Histórico por época de perdas e de precisão, recall, mAP50 e mAP50-95 **globais** na validação do autor. | Métrica por classe (não há a linha de buraco); desempenho em outro conjunto; qual época gerou `best.pt`. | REG, restrita: serve de regressão documental (ex.: "época 76 = 0,62851"), não de regressão do nosso adaptador. |
| `data.yaml` | YAML, 159 bytes | `nc: 5` e a ordem dos nomes: 0 Longitudinal Crack, 1 Transverse Crack, 2 Alligator Crack, 3 Pothole, 4 Other. | Origem, versão e licença do dataset (não há bloco de procedência); os caminhos `train/`, `val/`, `test/` apontam para pastas que não estão no repositório. | REG para o teste de contrato do mapeamento de classes (índice 3 → `buraco`). |
| `README.md` (card) | Markdown, 4.743 bytes | Métricas por classe reportadas pelo autor; base YOLOv8s pré-treinado em COCO; 640×640; lote 64; 76 épocas interrompidas pelo limite de 9 h do Kaggle; limitações declaradas (chuva, neblina, noite, trincas finas, desbalanceamento). | Reprodutibilidade: sem versão do `ultralytics`, sem URL nem licença do dataset, sem tamanhos de validação e teste. | QUAL |
| `assets/labels.jpg` | JPEG, 175.329 bytes | Distribuição de rótulos do treino, em figura. | Contagens exatas. | QUAL |
| `assets/train_batch0.jpg`, `train_batch1.jpg`, `train_batch2.jpg` | JPEG, 626.432, 481.263 e 554.567 bytes | Aparência das amostras de treino com aumento de dados. | Qualquer acerto ou erro do modelo: são lotes de **treino**, sem previsões. | QUAL |
| `best.onnx` | ONNX, 44.752.195 bytes, oid `590a20e8…a4aa753f` | Existe uma exportação ONNX nessa revisão. | Que corresponde à época 76 ou às métricas do card. | Fora do inventário de evidências; candidato de bancada sujeito a licença. |
| `best.pt` | PyTorch, 67.138.753 bytes, oid `8b8a587c…3b3694f1` | Idem | Idem. Formato potencialmente executável. | Idem |
| `best.torchscript` | TorchScript, 44.909.102 bytes, oid `529e88ab…769e6994` | Idem | Idem. Formato potencialmente executável. | Idem |
| `inference.py`, `requirements.txt` | Texto, 259 e 53 bytes | — | Conteúdo não lido; não executar. | INUT |

Não existem nesse repositório: matriz de confusão, curvas PR/P/R/F1, lotes de validação com previsões, anotações individuais ou imagens de teste.

### 2.2 Conferência dos números do R1.1

| Afirmação do R1.1 | Lido nesta sessão | Resultado |
|---|---|---|
| CSV com 76 épocas | 76 linhas de dados, épocas 1 a 76 | Confere |
| Última época: precisão 0,66197; recall 0,58278; mAP50 0,62851; mAP50-95 0,34463 | Época 76: 0,66197; 0,58278; 0,62851; 0,34463 | Confere |
| "Próximos dos números globais do card" | Card: 0,662; 0,583; 0,629; 0,345 | Confere (arredondamento) |
| Card: buraco com mAP50 0,782, precisão 0,706, recall 0,740 | Card (cópia de 2026-12-09): 0,782; 0,706; 0,740 | Confere como valor **do card**; não há CSV nem artefato que o sustente. |
| `data.yaml`: 5 classes, Pothole no índice 3 | `nc: 5`, índice 3 = Pothole | Confere |
| Tamanhos de `best.pt`, `best.onnx`, `best.torchscript` | 67.138.753; 44.752.195; 44.909.102 | Confere |
| Assets: CSV, distribuição de labels e três lotes de treino | Idem | Confere |

Observações adicionais, não registradas no R1.1:

- A época de maior mAP50 no CSV é a própria época 76 (a última). O card afirma que o modelo ainda melhorava quando o treino foi interrompido.
- O card atribui o treino a "RDD" com 26.869 imagens de Japão, Índia e República Tcheca. A versão do RDD não é nomeada. A quinta classe, "Other", não está entre as quatro classes que o README do RoadDamageDetector lista para o RDD2022; a origem desse rótulo não foi identificada.
- A listagem do Hugging Face informa que um arquivo do repositório foi marcado como suspeito pelo scanner, sem indicar qual.
- O CSV traz colunas de taxa de aprendizado de `lr/pg0` a `lr/pg7`, conferidas no [arquivo local](../../../benchmarks/reference/metrics/vinoth-assets.csv).
- A média simples das cinco classes do card (mAP50 0,616; precisão 0,649; recall 0,578) não fecha com o global do próprio card (0,629; 0,662; 0,583). Se o global for a média das classes, as duas tabelas vêm de avaliações diferentes. O 0,782 de buraco não deve ser associado à época 76.

## 3. Modelo 2 — `nsr51324/Road_Damage_Object_Detection`

Revisão: `65f582091e2e5d1e410fc2c450a5caffd6fc2122`. Base: https://huggingface.co/nsr51324/Road_Damage_Object_Detection/tree/65f582091e2e5d1e410fc2c450a5caffd6fc2122 (runs em `runs/detect/`).

Licença declarada no card: MIT para código e pesos (declarada pelo autor; divergente da cadeia Ultralytics; licença do dataset desconhecida). Todos os `args.yaml` lidos apontam para o mesmo `data: /content/road-damage-1/data.yaml`, que **não está no repositório**. Os nomes das 7 classes não estão nos textos, mas aparecem nas figuras arquivadas: alligator, block, crack, edge, longitudinal, pothole, transverse. Índices não confirmados.

Raiz do repositório: `.venv-1/`, `__pycache__/`, `runs/`, `.gitattributes`, `.gitignore`, `README.md`, `UI.py`, `yolo11n.pt` (5,61 MB), `yolo26n.pt` (5,54 MB), `yolov10n.pt` (5,86 MB). Não há notebook.

### 3.1 Runs de treino

| Run | `args.yaml` (modelo; épocas; paciência) | `results.csv` | Pesos (bytes; oid LFS do `best.pt`) | Demais arquivos |
|---|---|---|---|---|
| `yolov8_road` | `yolov8n.pt`; 50; 100 | 560 bytes, 3 épocas | `best.pt` 24.499.811 (`ab88f491…65e33195`); `last.pt` 24.499.939 | `labels.jpg`, `train_batch0..2.jpg`. Sem curvas, matriz ou lotes de validação. |
| `yolov8_road-2` | `yolov8n.pt`; 50; 10 | 6.451 bytes, 50 épocas | `best.pt` 6.251.882 (`3f4e705d…5e24f31e`); `last.pt` 6.251.882 | Curvas `BoxF1/PR/P/R_curve.png`; `confusion_matrix.png` e `_normalized.png`; `results.png`; `labels.jpg`; `train_batch0..2` e `12360..12362`; `val_batch0..2_labels.jpg` e `_pred.jpg` |
| `yolov10_road` | `yolov10n.pt`; 50; 3 | 6.462 bytes, 50 épocas | `best.pt` 5.756.474 (`26f8cb00…745b0615`); `last.pt` 5.756.474 | Mesmo conjunto de figuras de `yolov8_road-2` |
| `yolov11_road` | `yolo11n.pt`; **30**; 3 | ausente | ausentes | Apenas `args.yaml`, `labels.jpg`, `train_batch0..2.jpg` |
| `yolov11_road-2` | `yolo11n.pt`; 50; 3 | 3.563 bytes, 27 épocas | `best.pt` 5.471.386 (`23260e77…77558fc9`); `last.pt` 5.471.386 | Mesmo conjunto de figuras, sem `train_batch1236x` |

Todos: `imgsz 640`, `batch 16`. `labels.jpg` e `train_batch0..2.jpg` têm o mesmo identificador remoto nos cinco runs ([artifacts.csv](../../../benchmarks/reference/artifacts.csv)), ou seja, conteúdo idêntico. É indício forte do mesmo conjunto de treino.

### 3.2 Métricas lidas dos CSVs (registro de treino do autor)

Cada run abaixo usa, segundo o `args.yaml`, o mesmo arquivo de dados; ainda assim a tabela é descritiva, não um ranking: split e taxonomia não foram verificados.

| Run | Última época: precisão; recall; mAP50; mAP50-95 | Época de maior mAP50: precisão; recall; mAP50; mAP50-95 |
|---|---|---|
| `yolov8_road` | 3: 0,2916; 0,16065; 0,12502; 0,05767 | 2: 0,33399; 0,18236; 0,13016; 0,06104 |
| `yolov8_road-2` | 50: 0,58847; 0,39052; 0,39309; 0,2275 | 49: 0,58286; 0,39646; 0,39383; 0,22948 |
| `yolov10_road` | 50: 0,5875; 0,35253; 0,36944; 0,21705 | 49: 0,59337; 0,34963; 0,37031; 0,21518 |
| `yolov11_road-2` | 27: 0,52713; 0,34534; 0,32639; 0,18299 | 26: 0,5077; 0,34813; 0,3361; 0,18921 |

A época de maior mAP50-95 é outra em dois runs: `yolov10_road`, 50 (0,21705); `yolov11_road-2`, 24 (0,50896; 0,35038; 0,334; 0,18996). Em `yolov8_road-2` é a 49 e em `yolov8_road` é a 2. Maior mAP50 não identifica, portanto, a época do `best.pt`.

Card (reportado pelo autor, validação): YOLOv8n 0,5835; 0,3952; 0,3936; 0,2299 — YOLOv10n 0,5849; 0,3527; 0,3694; 0,2173 — YOLO11n 0,5093; 0,3504; 0,3344; 0,1905.

### 3.3 Pastas de validação

`val`, `val-2` e `val-3` contêm, cada uma, exatamente 12 arquivos: quatro curvas (`BoxF1`, `BoxPR`, `BoxP`, `BoxR`), duas matrizes de confusão (bruta e normalizada) e três pares `val_batchN_labels.jpg` / `val_batchN_pred.jpg` (N = 0, 1, 2). Não há `args.yaml`, CSV, JSON de previsões nem texto que diga qual modelo cada pasta avalia.

Os três arquivos `_labels.jpg` são idênticos nas três pastas (mesmo identificador remoto; 1.021.682, 1.027.621 e 895.476 bytes), portanto os mesmos lotes de validação; os `_pred.jpg` diferem. `confusion_matrix_normalized.png` de `val-2` é idêntico, por SHA-256, ao de `yolov10_road`.

As legendas das curvas PR arquivadas associam as pastas aos runs (AP50 de buraco; mAP50 de todas as classes):

| Pasta | Valores | Run correspondente | Valores do run |
|---|---|---|---|
| `val` | 0,602; 0,394 | `yolov8_road-2` | 0,602; 0,394 |
| `val-2` | 0,566; 0,369 | `yolov10_road` | 0,566; 0,369 |
| `val-3` | 0,564; 0,334 | `yolov11_road-2` | 0,563; 0,334 |

É indício forte da associação com o run. Qual arquivo de peso foi avaliado continua sem registro.

### 3.4 Artefatos por tipo

| Artefato | Onde | Permite concluir | NÃO permite concluir | Classe |
|---|---|---|---|---|
| `results.csv` | `yolov8_road`, `yolov8_road-2`, `yolov10_road`, `yolov11_road-2` | Histórico global por época no registro do autor; número de épocas efetivas. | Métrica por classe; métrica do `best.pt`; resultado em qualquer outro conjunto. | REG restrita (regressão documental). O de `yolov8_road` (3 épocas) é INUT como desempenho. |
| `args.yaml` | cinco runs | Hiperparâmetros, checkpoint inicial e caminho do `data.yaml`. | Conteúdo do dataset e nomes de classe. | REG para conferir associação run ↔ configuração. |
| Matrizes de confusão (PNG) | `yolov8_road-2`, `yolov10_road`, `yolov11_road-2`, `val*` | Nomes das 7 classes e contagens agregadas impressas na matriz bruta. | Resultado por amostra; limiar de confiança e IoU usados. | QUAL |
| Curvas PR, P, R, F1 (PNG) | idem | Forma das curvas e, na legenda da PR, AP50 por classe com três casas. | Pontos da curva com precisão. | QUAL |
| `results.png` | três runs | Tendência de treino. | Nada além do CSV. | QUAL (redundante) |
| Pares `val_batchN_labels/pred.jpg` | três runs e `val*` | Exemplos visuais de acertos e erros para orientar análise. | Caixas, classes e scores numéricos; TP, FP, FN contáveis com rigor. | QUAL |
| `train_batch*.jpg`, `labels.jpg` | cinco runs | Aparência e distribuição do treino. | Desempenho. | QUAL |
| Pastas `val`, `val-2`, `val-3` como conjunto | `runs/detect/` | Que houve três validações, associadas por indício forte a três runs (§3.3). | O arquivo de peso e o split avaliados. | QUAL; INUT para atribuir número a um peso. |
| `runs/detect/yolov11_road` | — | Que houve uma tentativa com 30 épocas. | Qualquer resultado. | INUT |
| `.venv-1/`, `__pycache__/`, `UI.py` | raiz | — | Não lidos; não executar. | INUT |
| `yolov8n/10n/11n/26n.pt` na raiz, `best.pt`, `last.pt` | raiz e `weights/` | Tamanho e oid. | Licença e procedência. | Fora do inventário de evidências. |

### 3.5 Conferência dos números do R1.1

| Afirmação do R1.1 | Lido nesta sessão | Resultado |
|---|---|---|
| `yolov8_road`: `best.pt` 24.499.811; última época 3; mAP50 0,12502 | Idem | Confere |
| `yolov8_road-2`: 6.251.882; 50; 0,39309 | Idem | Confere |
| `yolov10_road`: 5.756.474; 50; 0,36944 | Idem | Confere |
| `yolov11_road-2`: 5.471.386; 27; 0,32639 | Idem | Confere |
| Card: mAP50 de 0,3936, 0,3694 e 0,3344 | Idem | Confere |
| "Versão principal de YOLO11 não aparece com `best.pt`" | `yolov11_road` não tem `weights/` nem CSV | Confere |
| "Notebook mencionado no card não apareceu" | Card cita `Road_Damage.ipynb`; ausente da raiz | Confere |
| `val`, `val-2`, `val-3` e `yolov8_road-2` com matrizes, curvas e pares `val_batch0/1/2` | Idem; `yolov10_road` e `yolov11_road-2` também os têm | Confere, com acréscimo |
| "O run explicitamente indicado para YOLOv8 no card é `yolov8_road`" | A cópia do card lida (2026-11-18) indica o padrão `runs/detect/yolov8_road*/weights/best.pt` e menciona pastas duplicadas `*-2` | **Divergência leve**: o card usa curinga, não um run único. |

## 4. Divergências e achados

1. **Figshare (R1.1 §3):** o CC BY 4.0 atribuído ao registro Figshare do RDD2022 não foi confirmado; página e API não retornaram licença. Detalhe na matriz de licenças.
2. **Métricas do card do modelo 2 não coincidem com nenhuma linha de CSV.** Para YOLOv8n, o card (0,3936) fica entre a última época (0,39309) e a melhor (0,39383) de `yolov8_road-2`. Para YOLOv10n, o mAP50 do card coincide com a última época (0,3694), mas precisão e recall não. Para YOLO11n, o card (0,3344) fica entre a última (0,32639) e a melhor época (0,3361). A linha de CSV mais próxima do card é a de maior mAP50-95 de cada run: épocas 49, 50 e 24, com diferença máxima de 0,0013, 0,0026 e 0,0005. É compatível com uma validação separada do `best.pt` (pastas `val*`), sem registro que a documente.
3. **`yolov8_road/best.pt` tem 24,5 MB com `args.yaml` apontando `yolov8n.pt`**, enquanto o `best.pt` de `yolov8_road-2`, do mesmo checkpoint inicial, tem 6,25 MB. O run parou na época 3 de 50. Hipótese não verificada: checkpoint não finalizado, ainda com estado do otimizador. Não usar esse arquivo. O card informa 23,36 MB para o YOLOv8n, que é o tamanho desse arquivo (24.499.811 bytes = 23,36 MiB), mas suas métricas correspondem a `yolov8_road-2` (5,96 MiB). O card mistura dois runs na mesma linha.
4. **Associação `val*` ↔ run por indício forte, sem registro do peso avaliado** (§3.3).
5. **Dataset não identificado; índices das 7 classes não confirmados**: `data.yaml` ausente; card sem nome, URL ou licença do dataset. Os nomes constam das figuras.
6. **Repositório do modelo 2 contém ambiente virtual e cache Python versionados** e um `yolo26n.pt` que o card não diz ter usado. Reforça a regra de não executar nada dali.
7. **Modelo 1: dataset descrito como "RDD" de três países e classe "Other"** sem origem identificada; aviso de arquivo suspeito na listagem.
8. **Nenhum dos dois repositórios publica anotações individuais ou imagens de validação/teste soltas.** TP, FP e FN por amostra não são recuperáveis; o passo 3 do R1.1 §3.2 não pode ser cumprido com o que está publicado.

## 5. Síntese da classificação

| Classe | Itens |
|---|---|
| **REG** (regressão numérica, restrita a conferência documental e a teste de contrato) | `data.yaml` do modelo 1; `results.csv` do modelo 1; `results.csv` de `yolov8_road-2`, `yolov10_road`, `yolov11_road-2`; os cinco `args.yaml` |
| **QUAL** | Cards; matrizes de confusão; curvas; `results.png`; pares `val_batch*`; lotes de treino; `labels.jpg`; pastas `val*` |
| **INUT** | `yolov8_road` (3 épocas, peso anômalo); `yolov11_road` (sem resultado); scripts, ambiente virtual e cache; qualquer atribuição de métrica a um arquivo de pesos do modelo 2 |

Consequência para o T04: os artefatos publicados sustentam (a) um teste de contrato do mapeamento de classes do modelo 1 e (b) uma linha de base histórica "reportada pelo autor". Não sustentam regressão de detecção com caixas, nem comparação entre os dois modelos. A regressão do adaptador e do pós-processamento terá de usar fixtures sintéticas próprias (R1.1 §3.2 passo 4).

## 6. Não verificado nesta sessão

- Conteúdo de qualquer peso e das montagens de fotos (não abertos). As figuras foram abertas só em parte, na revisão.
- Arquivos brutos dos YAMLs e cards (lidos por intermédio do WebFetch; sem hash).
- Índices das 7 classes do modelo 2; projeto, versão e licença do dataset no Roboflow.
- Versão do RDD usada no modelo 1 e origem da classe "Other".
- Qual arquivo do modelo 1 foi marcado como suspeito.
- Época de origem de cada `best.pt`.
- Conteúdo de `inference.py`, `requirements.txt`, `UI.py`, `.gitignore` e `.venv-1/`.
- Histórico de commits dos dois repositórios além das revisões fixadas.
