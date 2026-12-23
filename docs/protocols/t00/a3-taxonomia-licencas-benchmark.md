# Taxonomia interna v0, matriz de licenças e protocolo de bancada (plano)

- **Tarefa:** T00 (preparação de T04)
- **Agente:** A3 — Visão computacional
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22
- **Commit base:** bad80f6
- **Revisão:** corrigido após a [revisão independente](../../reports/t00/revisao-a3.md) e alinhado ao [ADR-0002](../../adr/ADR-0002-decisoes-de-contrato-para-t01.md). Em conflito, vale o ADR-0002.

Este documento é planejamento. Nenhum peso, dataset ou imagem foi baixado; nenhum modelo foi executado; nenhuma métrica aqui é "medida por nós". Tudo o que vem de card ou CSV de terceiros é "reportado pelo autor". O A3 não é advogado: a matriz registra o que cada fonte diz e marca como pendência jurídica o que depende de interpretação.

Referências internas: [R1](../../superpowers/plans/lupa-do-asfalto-r1.md) §4 e T04; [R1.1](../../superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) §3, §3.1 e §3.2; inventário em [a3-inventario-artefatos-publicados.md](../../reports/t00/a3-inventario-artefatos-publicados.md).

## 1. Taxonomia interna v0

### 1.1 Princípios

1. O código interno é uma string estável (`class_code` de `detections`, R1 §3). Índices numéricos pertencem a um dataset ou a um arquivo de pesos em uma revisão específica e nunca são taxonomia universal.
2. Todo mapeamento externo → interno é declarado por (fonte, versão ou revisão, rótulo de origem). Sem essa tripla, não há mapeamento.
3. O detector em produção só devolve as classes do MVP (R1 §2, passo 5; ADR-0002, D-01). Os códigos auxiliares são marcações por imagem, usadas na seleção de negativos difíceis e na análise de erros. Não são classes do detector, não têm caixa e não entram no contrato.
4. Classe de origem sem correspondência não vira negativo. Fica "fora do escopo" e a imagem não é tratada como livre de alvo (R1.1 §3, segundo item).

### 1.2 Classes do MVP (R1 R4)

| Código interno | Nome | Definição operacional provisória | Saída do detector? |
|---|---|---|---|
| `buraco` | Buraco no pavimento | Cavidade com perda de material na pista de rolamento, com borda visível. Remendo íntegro não é buraco. | Sim |
| `descarte_irregular` | Descarte irregular (entulho) | Acúmulo de resíduo ou entulho depositado em via, calçada ou terreno lindeiro visível da via. Lixo ensacado em ponto de coleta regular precisa de regra no guia de rotulagem. | Sim |

As definições acima são ponto de partida para o guia ilustrado de rotulagem de T04; não estão congeladas.

### 1.3 Marcações de negativo difícil por imagem (R1 R4, R1 §4 passo 3, R1.1 §3.2 passo 2)

| Código interno | O que é | Confunde com |
|---|---|---|
| `aux_remendo` | Remendo ou reparo de pavimento | `buraco` |
| `aux_poca` | Poça ou água acumulada | `buraco` |
| `aux_tampa` | Tampa de poço de visita ou de caixa | `buraco` |
| `aux_caixa_captacao` | Caixa de captação, boca de lobo, grelha | `buraco` |
| `aux_mancha` | Mancha de óleo, umidade ou pintura | `buraco` |
| `aux_sombra` | Sombra projetada | `buraco`, `descarte_irregular` |
| `aux_junta` | Junta ou emenda de pavimento | `buraco` |
| `neg_sem_alvo` | Imagem revisada e confirmada sem nenhuma classe do MVP | — |

Decisão do integrador: os códigos `aux_*` só marcam a imagem como negativo difícil, sem caixa própria. Uma imagem pode ter várias marcações, inclusive junto de alvos do MVP. Só `neg_sem_alvo` afirma ausência de alvo e permite contar TN por imagem.

### 1.4 Mapeamento por fonte e versão

| Fonte e versão | Rótulo de origem | Código interno | Status do mapeamento |
|---|---|---|---|
| RDD2022 (README do RoadDamageDetector, cópia de 2026-12-08) | `D40` Pothole | `buraco` | Nome conferido no README. Critério de anotação do RDD e o nosso guia ainda não foram comparados. |
| RDD2022 | `D00` Longitudinal Crack, `D10` Transverse Crack, `D20` Alligator Crack | fora do MVP (candidatos de expansão) | Não são negativos. |
| RDD, versões anteriores a 2022 | Classes adicionais citadas no R1.1 | sem mapeamento | Não verificado nesta sessão: o README consultado lista apenas D00, D10, D20 e D40 e cita "oito tipos" na versão de 2018 sem nomeá-los. |
| HF `vinothvikas1987/pothole-detection-yolov8`, revisão `b001687`, `data.yaml` | índice `3` = Pothole | `buraco` | Conferido no `data.yaml` dessa revisão. Vale só para esse arquivo de pesos e essa revisão. |
| Idem | índices `0`, `1`, `2` = Longitudinal, Transverse, Alligator Crack | fora do MVP | Saídas descartadas no adaptador. |
| Idem | índice `4` = Other | sem mapeamento | O card descreve "Other" como mistura de tampas, remendos, manchas de óleo e marcações. Não corresponde 1:1 a nenhum `aux_*`; não usar como negativo rotulado. |
| HF `nsr51324/Road_Damage_Object_Detection`, revisão `65f5820` | `pothole` (nas figuras) | `buraco`, provisório | Nomes lidos nas [figuras arquivadas](../../../benchmarks/reference/charts/), nesta ordem: alligator, block, crack, edge, longitudinal, pothole, transverse. A ordem sugere índice 5 para `pothole`, mas o `data.yaml` não está no repositório: confirmar nos metadados do peso antes de usar qualquer índice. |
| Idem | `alligator`, `block`, `crack`, `edge`, `longitudinal`, `transverse` | fora do MVP | Não são negativos. Definições de `block`, `crack` e `edge` não documentadas. |
| Qualquer fonte externa | — | `descarte_irregular` | Sem fonte externa. Exige conjunto local autorizado (R1.1 §3). |

## 2. Matriz de licenças

Data da consulta de todas as linhas: **2026-12-22**. O WebFetch devolveu, em vários casos, cópia armazenada da página; a data dessa cópia aparece na coluna Status. Legenda de status: **VF** verificado na fonte; **DA** declarado pelo autor do card; **DIV** divergente entre fontes; **NV** não verificado nesta sessão. "Bancada" = uso interno de avaliação, sem redistribuição; "Produto" = produto fechado, SaaS para prefeitura. As duas colunas de elegibilidade são leitura técnica do A3 e não substituem parecer.

### 2.1 Dados

| Artefato | Licença declarada | URL da fonte | Status | Obrigações relevantes | Bancada? | Produto? | Pendência |
|---|---|---|---|---|---|---|---|
| RDD2022 — imagens | CC BY-SA 4.0 (README) | https://github.com/sekilab/RoadDamageDetector | VF no README (cópia 2026-12-08). DIV em relação ao R1.1: ver nota A. | Atribuição; compartilhar adaptações pela mesma licença. | Condicional: só após Gate 0 e decisão do integrador. | Pendente jurídico | Se modelo treinado em imagens BY-SA é "adaptação" e herda a obrigação. |
| RDD2022 — anotações | Não declarada separadamente | Idem | NV: o README fala só de "images". | Desconhecidas | Condicional | Pendente jurídico | Confirmar com os autores se as anotações seguem a licença das imagens. |
| RDD2022 — registro Figshare | Nenhuma licença retornada | https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547 e https://api.figshare.com/v2/articles/21431547 | DIV: a página não exibiu licença e a API devolveu licença nula (cópia 2026-12-22). O CC BY 4.0 citado no R1.1 **não foi confirmado**. | — | Não, enquanto divergente | Não | Conferência manual da página em navegador pelo integrador. |
| Dataset de origem do modelo HF 1 | Card: "RDD", 26.869 imagens de treino de Japão, Índia e República Tcheca; sem URL nem licença | https://huggingface.co/vinothvikas1987/pothole-detection-yolov8 | DA (cópia 2026-12-09) | Se for RDD, valem as linhas acima. | — | — | Versão exata do RDD e origem da quinta classe "Other" não identificadas. |
| Dataset de origem do modelo HF 2 | Card: dataset de dano viário hospedado no Roboflow, 7 classes; sem nome, URL ou licença. O card manda conferir a licença do dataset antes de uso comercial. | https://huggingface.co/nsr51324/Road_Damage_Object_Detection | NV (cópia 2026-11-18) | Desconhecidas | Não | Não | Identificar projeto e versão no Roboflow e sua licença. |
| Conjunto local Lupa do Asfalto (buraco e descarte) | A definir em contrato com o controlador | — | Não existe | LGPD, finalidade e autorização (R1 §5) | Sim, quando existir | Sim, quando existir | Gate 0, coleta autorizada, guia de rotulagem. |

**Nota A.** O README diz, em tradução livre, que as imagens do dataset estão sob CC BY-SA 4.0. O R1.1 registra divergência com um CC BY 4.0 no Figshare; nesta sessão o Figshare não mostrou licença alguma. Até resolver, tratar o RDD2022 pela hipótese mais restritiva (BY-SA).

### 2.2 Código e runtimes

| Artefato | Licença declarada | URL da fonte | Status | Obrigações relevantes | Bancada? | Produto? | Pendência |
|---|---|---|---|---|---|---|---|
| RoadDamageDetector — código do repositório | MIT (barra lateral do GitHub) | https://github.com/sekilab/RoadDamageDetector | VF (cópia 2026-12-08). O README não cita a licença do código. | Manter aviso de copyright. | Sim, só leitura; não executar. | Não se aplica: não incorporamos código. | Modelos treinados citados no repositório: licença NV. |
| EgoBlur — código | Apache-2.0 (barra lateral) | https://github.com/facebookresearch/EgoBlur | VF (cópia 2026-10-23) | Avisos e NOTICE; não usar marcas. | Sim | Sim, em tese | Conferir licenças das dependências na revisão escolhida. |
| RF-DETR — pacote `rfdetr` | Apache-2.0 | https://github.com/roboflow/rf-detr e https://roboflow.com/model-licenses/rf-detr | VF (cópias 2026-11-27 e 2026-12-22) | Avisos de licença. | Sim | Sim, em tese | O extra `rfdetr[plus]` traz variantes sob PML 1.0: não instalar. |
| RT-DETR — código | Apache-2.0 (barra lateral) | https://github.com/lyuwenyu/RT-DETR | VF (cópia 2026-10-30) | Avisos de licença. | Sim | Sim, em tese | Ver pesos em 2.3. |
| YOLOX — código | Apache-2.0 (barra lateral) | https://github.com/Megvii-BaseDetection/YOLOX | VF (cópia 2026-11-14) | Avisos de licença. | Sim | Sim, em tese | Sinais de manutenção não conclusivos. |
| Runtime Ultralytics (pacote `ultralytics`) | AGPL-3.0 ou Enterprise paga | https://www.ultralytics.com/license, https://ultralytics.com/licenses, https://github.com/ultralytics/ultralytics | VF (cópias 2026-12-22 e 2026-12-16). Ver nota B. | AGPL: abrir o projeto inteiro. Caso contrário, licença Enterprise. | Pendente jurídico: a página inclui uso interno e P&D não aberto entre os casos pagos. | Não, sem Enterprise | Custo e termos da Enterprise; alcance da AGPL sobre pesos. |
| Hugging Face 1 — `inference.py`, `requirements.txt` | Apache-2.0 (tag do repositório) | https://huggingface.co/vinothvikas1987/pothole-detection-yolov8/tree/b001687443175e43442f63bef4691c3546629def | DA | — | Não executar (regra do T00 e do R1.1). | Não | Conteúdo não lido. |
| Hugging Face 2 — `UI.py`, `.venv-1`, `__pycache__` | MIT (card) | https://huggingface.co/nsr51324/Road_Damage_Object_Detection/tree/65f582091e2e5d1e410fc2c450a5caffd6fc2122 | DA | — | Não executar. | Não | Ambiente virtual versionado no repositório: tratar como não confiável. |

**Nota B (confirmação do ponto de partida do integrador).** As duas páginas da Ultralytics listam entre os casos que exigem Enterprise: ferramentas internas de empresa, plataformas SaaS que usam YOLO nos bastidores, qualquer produto ou serviço comercial, P&D não totalmente aberto e uso de modelos treinados ou ajustados em contexto proprietário. A página `/license` afirma ainda que os modelos treinados com Ultralytics YOLO ficam sob AGPL-3.0 por padrão e que essa licença alcança o código de treino e os modelos por ele produzidos. Ponto confirmado. Se essa afirmação do fornecedor se sustenta juridicamente para pesos é pendência jurídica; para o plano, adotamos a leitura do fornecedor.

### 2.3 Pesos

| Artefato | Licença declarada | URL da fonte | Status | Obrigações relevantes | Bancada? | Produto? | Pendência |
|---|---|---|---|---|---|---|---|
| EgoBlur Gen2 — rosto e placa (~400 MB cada) | Apache 2.0 | https://projectaria.com/tools/egoblur e https://projectaria.com/tools/egoblur/license/ | VF: o FAQ declara Apache 2.0 para os dois modelos Gen2; o "model license agreement" exibido é o texto padrão da Apache 2.0. | Avisos de licença. Download exige informar e-mail e aceitar o acordo; a página descreve o acesso como voltado a pesquisadores. | Condicional: o download cria cadastro com e-mail, o que pede autorização do Theo. | Sim, em tese | Arquivos `.jit` (TorchScript) são potencialmente executáveis: isolar. Dados de treino dos pesos: NV. |
| EgoBlur Gen1 — rosto e placa | Apache 2.0 segundo README e card HF, sem distinguir geração | https://github.com/facebookresearch/EgoBlur e https://huggingface.co/projectaria/EgoBlur | VF parcial: README (cópia 2026-10-23) e card HF (cópia 2026-11-13) dizem que "o modelo" é Apache 2.0. A página do Project Aria só nomeia Gen2 e não informa tamanho do Gen1. | Idem | Condicional | Pendente | Confirmar que o acordo cobre também o Gen1. Preferir Gen2 (R1.1 §4). |
| RF-DETR Nano — pesos de detecção | Apache 2.0 | https://roboflow.com/model-licenses/rf-detr | VF (cópia 2026-12-22); README coincide. | Avisos de licença. | Sim | Sim, em tese | Dados de pré-treino e seus termos: NV. |
| RF-DETR Small — pesos de detecção | Apache 2.0 | Idem | VF | Idem | Sim | Sim, em tese | Idem |
| RF-DETR Atto, Femto, Pico, XL, 2XL (detecção) | Platform Model License 1.0 | Idem | VF | Uso comercial próprio exige plano ou add-on Roboflow. | Não | Não | Fora do escopo; listadas para evitar instalação acidental. |
| RT-DETR — pesos pré-treinados | Não declarada à parte | https://github.com/lyuwenyu/RT-DETR | NV: a página não fala em licença de pesos nem dos dados (COCO, Objects365). | Desconhecidas | Pendente | Pendente | Termos dos pesos e dos dados de pré-treino. |
| YOLOX — pesos pré-treinados | Não declarada à parte | https://github.com/Megvii-BaseDetection/YOLOX | NV | Desconhecidas | Pendente | Pendente | Idem |
| HF 1 — `best.pt`, `best.onnx`, `best.torchscript` (revisão `b001687`) | Apache-2.0 (tag e card) | https://huggingface.co/vinothvikas1987/pothole-detection-yolov8 | DA e DIV: a Ultralytics afirma AGPL-3.0 por padrão para modelos treinados com YOLO; o card relata treino em "RDD", cujas imagens o README dá como CC BY-SA 4.0. | Indefinidas até resolver a divergência. | Não: bloqueado até decisão de licença do Theo | Não | Cadeia Ultralytics + RDD. A listagem do HF avisa que um arquivo foi marcado como suspeito pelo scanner, sem dizer qual. Converter para ONNX não muda a licença (R1.1 §3.1). |
| HF 1 — checkpoint de pré-treino | YOLOv8s pré-treinado em COCO (card) | Idem | DA; termos do checkpoint e do COCO: NV | Cadeia Ultralytics (nota B). | — | Não | — |
| HF 2 — `runs/detect/*/weights/{best,last}.pt` (revisão `65f5820`) | MIT para código e pesos (card) | https://huggingface.co/nsr51324/Road_Damage_Object_Detection | DA e DIV pela mesma razão Ultralytics; licença do dataset desconhecida. | Indefinidas | Não: bloqueado até decisão de licença do Theo; depois, identificar o dataset | Não | Associação peso/run/métrica (ver inventário). |
| HF 2 — checkpoints `yolov8n.pt`, `yolov10n.pt`, `yolo11n.pt` (e `yolo26n.pt`, não usado segundo o card) | Pesos oficiais Ultralytics (card) | Idem e https://github.com/ultralytics/ultralytics | DA; o README da Ultralytics não traz termos específicos dos pesos. | Cadeia Ultralytics (nota B). | Não | Não | Checkpoints de terceiros redistribuídos em repositório alheio. |

### 2.4 Redatores alternativos ao EgoBlur

O R1.1 §4 exige comparar o EgoBlur com ao menos uma alternativa elegível. Nenhuma das consultadas está elegível hoje sem ressalva.

| Artefato | Licença declarada | URL da fonte | Status | Observação | Bancada? | Produto? | Pendência |
|---|---|---|---|---|---|---|---|
| understand-ai/anonymizer — código | Apache-2.0 | https://github.com/understand-ai/anonymizer | VF (cópia 2026-09-27) | Rosto e placa. Repositório arquivado em 2022; stack TensorFlow antiga (Python 3.6). | Só como referência | Não | — |
| understand-ai/anonymizer — pesos (`.pb` no Google Drive) | Não declarada | Idem | NV | A página só licencia as imagens de exemplo (CC BY 4.0). | Não | Não | Licença dos pesos. |
| ORB-HD/deface — código | MIT | https://github.com/ORB-HD/deface | VF (cópia 2026-09-27) | Apenas rostos; não cobre placas. ONNX Runtime ou OpenCV. | Sim, para rostos | Pendente | Precisa de detector de placa complementar. |
| deface — modelo `centerface.onnx` embutido | Não declarada à parte; o código CenterFace de origem é citado como MIT | Idem | NV para o arquivo de modelo | — | Pendente | Pendente | Licença do arquivo de modelo e dos dados de treino. |
| OpenCV Zoo — YuNet (rosto) | — | https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet | NV: busca recusada (robots). | — | — | — | Consultar manualmente. |
| Redator próprio de placas Mercosul | Nossa | — | Não existe | RF-DETR Nano ou Small ajustado em dados locais autorizados. | Após Gate 0 | Sim | Depende de coleta e rotulagem. |

**Candidata, não aprovada:** `deface` (rostos) + detector próprio de placas em RF-DETR, a comparar com o EgoBlur Gen2. O integrador a mantém como candidata. Faltam a licença do `centerface.onnx` e o detector de placas, que não existe. O `understand-ai/anonymizer` fica como referência histórica.

## 3. Protocolo de bancada do T04 (plano)

Nada desta seção foi executado. Execução depende do Gate 0 ou de autorização expressa de prova técnica (handoff, regra 3).

### 3.1 Conjunto congelado único

- Um único conjunto de teste para todos os candidatos, formado por imagens **já anonimizadas** da câmera real do kit, com o mesmo perfil de câmera e a mesma resolução de entrada. Sem ele, não há comparação.
- Manifesto imutável: `sample_id`, `sha256`, rota, dia, turno, perfil de câmera, split, classe, caixa verdadeira, marcações de negativo difícil da imagem, `license_ref`. O digest do manifesto é registrado antes de qualquer execução (campo `data_manifest_digest` de `model_versions`).
- Separação por **grupo de rota/corredor e dia**: nenhum grupo aparece em mais de um split; interseção de grupos e de imagens entre treino, validação e teste deve ser vazia e é verificada por asserção automática (R1 T04). Sugestão inicial 70/15/15 em grupos. Frames quase idênticos são deduplicados antes do split.
- Uma rota e um dia de teste são reservados antes de qualquer otimização (R1.1 §3). O teste é lacrado: não serve para ajustar limiar, escolher modelo nem depurar.
- Datasets públicos (RDD2022) e artefatos de card não entram no conjunto de teste; servem, no máximo, de pré-treino ou de baseline histórico. O baseline histórico está em [benchmarks/reference](../../../benchmarks/reference/README.md).
- Limiar de confiança calibrado apenas na validação, congelado por candidato e registrado antes de abrir o teste.

### 3.2 Regra de pareamento

Por imagem e por classe interna:

1. Descartar previsões abaixo do limiar congelado e as de classes fora do MVP.
2. Ordenar as previsões por confiança decrescente.
3. Cada previsão é pareada com a caixa verdadeira **da mesma classe**, ainda não pareada, de maior IoU, desde que IoU ≥ 0,5. Pareamento 1:1.
4. Previsão pareada = TP. Previsão sem par (inclusive duplicata sobre alvo já pareado) = FP. Caixa verdadeira sem par = FN.
5. TN só existe por imagem: imagem anotada como `neg_sem_alvo` em que nenhuma previsão passa do limiar. Não se contam pixels (R1.1 §3.2 passo 2).

### 3.3 Definições

| Indicador | Definição | Observação |
|---|---|---|
| Precisão | TP / (TP + FP), por classe, no limiar congelado | Indefinida se TP + FP = 0; reportar como "sem previsões", não como 0 ou 1. |
| Recall de caixa | TP / (TP + FN), por classe, no limiar congelado | Indefinido se não houver alvo na classe. |
| AP50 | Área sob a curva precisão × recall da classe, com IoU ≥ 0,5, variando o limiar | Não é a precisão no limiar. Declarar o método de interpolação e usar o mesmo em todos os candidatos. |
| Recall de ocorrência (ponta a ponta) | Ocorrências reais da rota de referência detectadas em ao menos uma passagem / ocorrências reais existentes | Inclui perdas de captura e de amostragem (R1 §4 passo 5). Reportado separado do recall de caixa. |
| Falsos por km | FP no limiar congelado / km válidos percorridos no conjunto de teste | Declarar o denominador e o espaçamento de captura (5, 10 ou 20 m). |
| Latência P50 e P95 | Percentis do tempo por imagem, em lote 1, após aquecimento, no hardware de referência | Reportar duas medidas: só inferência, e ponta a ponta (decodificação, pré e pós-processamento). Declarar número de amostras. |
| Memória | Pico de RAM do processo e pico de memória de GPU durante a execução | Mesmo hardware e mesmo lote para todos. |
| Vazão | Imagens por segundo sustentadas | Base do cálculo de GPU-horas do R1 §10. |
| Custo | Custo/km = custo incremental do pipeline no período / km válidos cobertos; custo por 1.000 imagens | Usar a planilha do R1 §10; explicitar o denominador. |

Todo número sai com numerador, denominador e intervalo de confiança (proposta: Wilson a 95% para proporções; bootstrap por grupo de rota para AP50). Metas do R1 para buraco: precisão ≥ 80% e recall ≥ 60% em rota nunca vista. São metas, não resultados.

### 3.4 Teste ouro da métrica (R1 T04)

Fixture sintética, sem imagem: caixas verdadeiras e previsões construídas de modo que o pareamento produza TP = 4, FP = 1, FN = 2.

- Precisão = 4 / (4 + 1) = 4/5 = **0,8**.
- Recall = 4 / (4 + 2) = 4/6 = **2/3** ≈ 0,6667.
- Conferência cruzada: F1 = 2·TP / (2·TP + FP + FN) = 8 / 11 ≈ 0,7273, igual a 2 · 0,8 · (2/3) / (0,8 + 2/3).

Os casos complementares já existem como dados, sem teste automatizado:

| Arquivo | Casos | TP | FP | FN | TN-imagem | Precisão | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| [reference/contract-cases.json](../../../benchmarks/reference/contract-cases.json) | 10 | 3 | 5 | 4 | 1 | 3/8 | 3/7 |
| [contract/threshold-cases.json](../../../benchmarks/contract/threshold-cases.json) | 8 | 4 | 3 | 3 | 1 | 4/7 | 4/7 |

Eles cobrem previsão duplicada, IoU de 0,49, 0,50 e 0,51, score de 0,399 e 0,40, classe errada, ordem de pareamento e TN por imagem. Limiares inclusivos: score ≥ 0,4 e IoU ≥ 0,5. O 0,4 é parâmetro dos casos, não o limiar calibrado da §3.1. Nenhum dos dois arquivos é a fixture ouro TP = 4, FP = 1, FN = 2, que o T01 ou o T04 ainda precisa criar. Também falta caso com precisão indefinida (classe sem previsões) e AP50.

### 3.5 Candidatos e ordem

Por decisão do integrador, a ordem antecipa o RF-DETR em relação ao R1.1 §3.1. Os modelos com YOLO da Ultralytics ficam bloqueados até decisão de licença do Theo.

| Ordem | Candidato | Papel | Condição para entrar |
|---|---|---|---|
| 0 | Fixtures sintéticas | Teste de contrato do adaptador e da métrica | Nenhuma. 18 casos já existem (§3.4). |
| 1 | RF-DETR Nano e RF-DETR Small | Primeiro detector de buraco a medir | Não há pesos de dano viário: exige ajuste em dados autorizados. Depende da decisão sobre o RDD2022 ou do conjunto local. |
| 2 | RT-DETR ou YOLOX | Comparador adicional do R1 | Após validar licença de pesos e de dados de pré-treino. |
| Bloqueado | HF 1, `best.onnx`, saída do índice 3 | Comparador com YOLO da Ultralytics | Decisão de licença do Theo; depois, procedência dos dados (RDD), verificação de hash e estrutura e carga sem o pacote `ultralytics`. |
| Bloqueado | HF 2, `yolov8_road-2` e `yolov10_road` | Opções leves com YOLO da Ultralytics | Decisão de licença do Theo; depois, identificar o dataset e confirmar índices e associação peso/run nos metadados do peso. |
| — | Descarte irregular | Detector e métricas à parte | Só com conjunto local autorizado. |

Privacidade, na mesma bancada e antes dos detectores: EgoBlur Gen2 contra a candidata da §2.4, ainda não aprovada, nas imagens reais do kit, com auditoria manual de 500 imagens (gate amostral do R1, sem garantia de risco zero). A utilidade do detector é medida nas imagens já tratadas.

Risco de cronograma: com os modelos Ultralytics bloqueados, o primeiro número de bancada depende de treino próprio (item 1) e, portanto, de dados autorizados.

### 3.6 Registro obrigatório por execução

Candidato e revisão; SHA-256 dos pesos; digest do manifesto; hash da configuração; limiar congelado; hardware, sistema, versões e seed; comandos; contagens TP, FP, FN e TN por classe; todos os indicadores da §3.3; `license_ref`. Comparação entre candidatos só com o mesmo conjunto, resolução, política de limiar e hardware.

## 4. O que não foi feito

Sem download de pesos, datasets ou imagens. Sem execução de código de terceiros. Sem inferência, treino ou medição. O A3 não copiou imagem, curva ou código externo; os CSVs e gráficos hoje em `benchmarks/reference/` entraram depois, no commit b474da7. Sem cálculo de SHA-256 dos pesos: os identificadores LFS citados no inventário são os publicados pelo Hugging Face.

## 5. Perguntas abertas

### Dependem do integrador

1. **Respondida.** Auxiliares (§1.3): só marcação de negativo difícil por imagem, sem caixa.
2. **Respondida (ADR-0002, D-01).** `class_code` usa `buraco` e `descarte_irregular`.
3. Confirmar manualmente, em navegador, a licença exibida no registro Figshare do RDD2022.
4. **Respondida em parte.** `deface` + detector próprio de placas fica como candidata, não aprovada. A escolha segue aberta.
5. Autoriza, após o Gate 0, o cadastro com e-mail exigido para baixar o EgoBlur? Com qual e-mail?
6. Hardware de referência da bancada (CPU, GPU) e orçamento de GPU.
7. **Respondida.** Antecipa o RF-DETR. Modelos com YOLO da Ultralytics ficam bloqueados até decisão de licença do Theo.

### Dependem de parecer jurídico

1. Modelo treinado em imagens CC BY-SA 4.0 é obra derivada sujeita ao compartilhamento pela mesma licença? E as anotações do RDD2022, que licença têm?
2. Usar apenas um ONNX exportado de modelo Ultralytics, sem o pacote `ultralytics`, em SaaS fechado, ainda exige Enterprise ou abertura sob AGPL? A leitura do fornecedor é que sim.
3. Bancada interna, sem distribuição nem serviço a terceiros, com pesos de origem Ultralytics: permitida sob AGPL ou enquadrada como "uso interno" pago?
4. As tags Apache-2.0 e MIT dos dois cards do Hugging Face têm algum valor diante das licenças a montante?
5. Termos de COCO e Objects365 nos pesos pré-treinados de RT-DETR, YOLOX e RF-DETR.
6. O acordo de download do EgoBlur cria alguma restrição além da Apache 2.0 para uso comercial municipal?
