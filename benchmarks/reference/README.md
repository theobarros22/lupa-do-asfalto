# Base de avaliação de referência — R1.2

Origem: referências públicas consultadas em 22/12/2026. Pacote de evidências de autores externos e fixtures de contrato próprias. Os modelos ainda não foram executados pelo Lupa do Asfalto.

## Arquivos

- [Históricos originais](metrics/) — cinco CSVs com 206 linhas de épocas no total, incluindo perdas e métricas por época.
- [Última época de cada execução](last-epoch-summary.csv) — valores extraídos dos CSVs e respectivos hashes.
- [Métricas declaradas pelos autores](card-metrics.csv) — resultados globais e por classe; FPS em hardware não reproduzido.
- [Gráficos publicados](charts/) — 39 PNGs de resultados, matrizes e curvas de precisão, recall, PR e F1; seis conjuntos de validação/treino. Gráficos são evidência externa de licença MIT declarada no card nsr, com atribuição e origem no catálogo.
- [Catálogo de artefatos](artifacts.csv) — 116 entradas com origem, revisão, tamanho, identificador remoto, URL, estado de aquisição e SHA-256 quando arquivado.
- [Pares visuais](visual-pairs.csv) — 18 pares (36 montagens) de anotações e previsões, provenientes de seis runs. A análise individual é pendente; as imagens de treino também estão catalogadas. As fotos são referenciadas por links fixos, com redistribuição condicionada à confirmação das permissões e à revisão de privacidade.
- [Casos de contrato](contract-cases.json) — dez cenários sintéticos com boxes, scores e resultados TP, FP, FN e TN esperados; servem para validar o avaliador e as métricas, sem requerer modelo ou imagem.

## Resultados e uso

| Fonte / execução | Épocas | Precisão | Recall | mAP50 | mAP50-95 |
|---|---:|---:|---:|---:|---:|
| vinoth YOLOv8s | 76 | 0,66197 | 0,58278 | 0,62851 | 0,34463 |
| nsr yolov8_road | 3 | 0,29160 | 0,16065 | 0,12502 | 0,05767 |
| nsr yolov8_road-2 | 50 | 0,58847 | 0,39052 | 0,39309 | 0,22750 |
| nsr yolov10_road | 50 | 0,58750 | 0,35253 | 0,36944 | 0,21705 |
| nsr yolov11_road-2 | 27 | 0,52713 | 0,34534 | 0,32639 | 0,18299 |

Valores da última época, não necessariamente do checkpoint best. O card vinoth informa, para buracos, precisão 70,6%, recall 74,0% e mAP50 78,2%. Os autores relatam limitações em chuva e à noite, e confundidores como remendos e tampas. O card nsr informa outro resultado de validação e não identifica inequivocamente qual peso corresponde a cada pasta; manter essa diferença e verificar o split antes de estabelecer baseline. Não fazer ranking entre datasets distintos.

## Casos positivos e negativos

Nos pares visuais, conferir a correspondência entre imagem rotulada e previsão pelo identificador e região da montagem. Classificar como TP quando uma previsão da classe coincide com anotação pelo IoU estabelecido; FP para previsão sem correspondência; FN para anotação sem correspondência; TN por imagem negativa sem previsão após limiar. Não extrair contagens ou coordenadas precisas de montagens sem anotação original. Registrar ambiguidades e amostras que não podem ser avaliadas.

Prioridades para o banco de erros: buracos claros e parcialmente ocultos, pequenos ou múltiplos, asfalto perfeito, remendos, tampas, juntas, sombras, poças, marcas viárias e trincas; testar chuva, noite, reflexo, vibração e baixa resolução. Os dez casos sintéticos representam parte desses cenários em nível de contrato. A cobertura fotográfica local e o descarte irregular permanecem pendentes.

Em T01, validar os 10 casos sintéticos com matching 1:1 (maior confiança primeiro), threshold 0,4 e IoU 0,5. Totais esperados: TP 3, FP 5, FN 4, TN-imagem 1; precisão 3/8, recall 3/7. As predições são caixas fornecidas ao avaliador após eventual pós-processamento do detector. Em T04, obter imagens e labels autorizadas, registrar manifesto por amostra, preservar splits, congelar holdout local, avaliar resultados por classe, threshold, condição e hardware. Nunca usar o conjunto de validação para ajustar limiares e depois relatá-lo como teste independente.

## Fontes e atribuição

- [vinothvikas1987 — pothole-detection-yolov8](https://huggingface.co/vinothvikas1987/pothole-detection-yolov8/tree/b001687443175e43442f63bef4691c3546629def). Apache-2.0 declarado no card; confirmar separadamente dados, pesos e componentes Ultralytics.
- [nsr51324 — Road_Damage_Object_Detection](https://huggingface.co/nsr51324/Road_Damage_Object_Detection/tree/65f582091e2e5d1e410fc2c450a5caffd6fc2122). MIT declarado no card; gráficos e CSVs creditados ao autor. Dataset Roboflow exato e direitos de mídia não confirmados. Pesos não arquivados.
- [RDD2022, Arya et al., DOI 10.6084/m9.figshare.21431547](https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547) — 47.420 imagens, mais de 55.000 ocorrências anotadas, 6 países e 4 classes. A divergência CC BY 4.0 / CC BY-SA 4.0 descrita no complemento R1.1 deve ser resolvida antes de incorporar as imagens.
- [RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector/tree/e3be59406501ec95c2c2940a72bc2799bbede035), [KartaView Android](https://github.com/kartaview/android/tree/f7caec2d1bbeab1722348d3058addfa0b608699f), [EgoBlur](https://github.com/facebookresearch/EgoBlur/tree/28133e56a98e11fcce591dcd1d502a45b09d8fab) e [Road-infrastructure-detection](https://github.com/kshamaakumar/Road-infrastructure-detection/tree/a6b50131eaecaea1d84f82b34ffaf1d131447bfe) — referências para avaliação de captura, coleta, anonimização e detecção. Usar os critérios do R1 para testar os módulos; os números acima referem-se exclusivamente aos dois modelos HF.

Esta base não contém fotos individuais com ground truth em formato de treinamento, pesos ou resultados de inferência produzidos pelo projeto. O próximo agente deve distinguir resultados de origem, testes sintéticos, validação local e piloto de campo.

## Verificação desta entrega

Foram comparados tamanho e SHA-256 dos 44 arquivos arquivados com o catálogo local, contadas as 206 épocas e conferidos os 18 pares. A execução independente de matching geométrico dos 10 casos sintéticos obteve TP=3, FP=5, FN=4, TN-imagem=1, conforme as expectativas. Essa verificação exercita os dados sintéticos, não um detector treinado.
