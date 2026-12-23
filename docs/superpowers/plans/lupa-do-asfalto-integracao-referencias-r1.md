# Lupa do Asfalto — integração de referências técnicas (R1.1)

Complemento ao [plano R1](lupa-do-asfalto-r1.md) e ao [handoff](lupa-do-asfalto-handoff-r1.md). Este documento registra decisões e ensaios propostos para os agentes, preservando as etapas e os gates existentes. As referências foram examinadas por documentação pública, metadados dos repositórios e trechos específicos de código. Nenhum modelo foi executado, nenhum desempenho foi medido com estas referências e nenhum código externo foi incorporado.

## 1. Conclusão e inventário verificável

O sistema pode reunir captura georreferenciada, visão computacional, privacidade e gestão de manutenção em uma única cadeia, com módulos substituíveis. Os quatro projetos são referências de engenharia distintas. O RoadDamageDetector foi enviado duas vezes e aparece uma única vez no inventário.

| Referência e revisão consultada | Evidência observada | Decisão |
| --- | --- | --- |
| [RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector/tree/e3be59406501ec95c2c2940a72bc2799bbede035), MIT, commit 2025-10-23 | RDD2022 reúne imagens de seis países com caixas Pascal VOC. As classes D00, D10, D20 e D40 descrevem trincas longitudinais, transversais, em malha e buracos. A pesquisa e os desafios posteriores também constam do README. | Candidato de dados e benchmark de detecção de buracos. Reavaliar em cenas brasileiras. |
| [Road-infrastructure-detection](https://github.com/kshamaakumar/Road-infrastructure-detection/tree/a6b50131eaecaea1d84f82b34ffaf1d131447bfe), commit 2023-03-17 | Protótipo com Raspberry Pi em veículo de coleta, filtragem preliminar de fotos, inferência central RCNN/VGG16 e mapa Django/OSM. O README exige obtenção separada de um arquivo de modelo. Há licenças Apache-2.0 em MainApp/PotholeDetector e RaspberryPiApp, sem licença abrangente da raiz identificada na consulta. | Aproveitar o fluxo de frota, envio posterior e análise central. Implementação própria sobre a stack do R1. |
| [KartaView Android](https://github.com/kartaview/android/tree/f7caec2d1bbeab1722348d3058addfa0b608699f), MIT, commit 2025-03-29 | Captura Camera2, sequências persistentes, associação de localização a frames, persistência de posição e horário, serviço de upload e associação de posição a segmentos de via. | Consolidar padrões de captura e tolerância a interrupções em Kotlin/CameraX/Room/WorkManager. |
| [EgoBlur](https://github.com/facebookresearch/EgoBlur/tree/28133e56a98e11fcce591dcd1d502a45b09d8fab), Apache-2.0, commit 2026-11-14 | Modelos Gen1 e Gen2 e CLI para mascarar faces e placas. Gen2 permite ajustar limiares independentes, NMS, expansão de regiões e perfis de câmera Aria. O README documenta possíveis placas visíveis quando a confiança é baixa. | Candidato da bancada de privacidade, comparado com pelo menos uma alternativa elegível, em imagens Android reais autorizadas. |

Todos os quatro repositórios figuravam como não arquivados nos metadados consultados. Idade de um commit, estado de arquivamento e popularidade não demonstram manutenção ativa, compatibilidade com nossa stack ou adequação ao Brasil.

### Evidências pontuais no código

- KartaView [FramePersistenceManager.java](https://github.com/kartaview/android/blob/f7caec2d1bbeab1722348d3058addfa0b608699f/app/src/main/java/com/telenav/osv/recorder/persistence/frame/FramePersistenceManager.java) persiste frame, localização e timestamp. [SequenceEntity.java](https://github.com/kartaview/android/blob/f7caec2d1bbeab1722348d3058addfa0b608699f/app/src/main/java/com/telenav/osv/data/sequence/database/entity/SequenceEntity.java) contém identificador, posição inicial, tamanho em disco e identificador remoto. [PositionMatcher.java](https://github.com/kartaview/android/blob/f7caec2d1bbeab1722348d3058addfa0b608699f/app/src/main/java/com/telenav/osv/manager/location/PositionMatcher.java) associa posição a segmentos recebidos do servidor. Essas evidências fundamentam o desenho local de turnos e cobertura.
- EgoBlur [CLI Gen2](https://github.com/facebookresearch/EgoBlur/blob/28133e56a98e11fcce591dcd1d502a45b09d8fab/gen2/script/demo_ego_blur_gen2.py) expõe detectores e limiares distintos. Nossa integração exige inicialização e verificação dos dois detectores. Uma falha de um deles bloqueia o processamento da foto.
- Road-infrastructure-detection [licenças locais do detector](https://github.com/kshamaakumar/Road-infrastructure-detection/blob/a6b50131eaecaea1d84f82b34ffaf1d131447bfe/MainApp/PotholeDetector/LICENSE) e [da aplicação embarcada](https://github.com/kshamaakumar/Road-infrastructure-detection/blob/a6b50131eaecaea1d84f82b34ffaf1d131447bfe/RaspberryPiApp/LICENSE). O README descreve o protótipo e o fluxo; não há medição reproduzida do desempenho nem autorização abrangente confirmada para os demais conteúdos.

## 2. Arquitetura integrada

```mermaid
flowchart LR
  A["Android / câmera + GPS"] --> B["Spool privado / Room"]
  B -->|"Sincronização autenticada"| C["Ingestão FastAPI"]
  C --> D["Storage privado / quarentena"]
  C --> Q["Fila persistente PostgreSQL"]
  Q --> E["Worker de privacidade"]
  D --> E
  E -->|"Imagem tratada e validada"| F["Detecção de buraco / entulho"]
  E -->|"Falha"| X["Quarentena e revisão"]
  F --> G["Localização estimada"]
  G --> H["PostGIS / associação de observações"]
  H --> I["Painel municipal e revisão"]
  I --> J["Ordem de serviço"]
  J --> K["Nova captura e verificação do reparo"]
  K --> I
```

A arquitetura R1 permanece Kotlin/CameraX, Room, WorkManager, FastAPI, PostgreSQL/PostGIS, storage S3 privado, worker Python e painel React/MapLibre. Em T01, usar as interfaces e entidades já especificadas no R1. A biblioteca de modelos deve suportar substituição por configuração e versão aprovada. Evitar um serviço distribuído por algoritmo no primeiro piloto.

| Módulo | Entrada e saída |
| --- | --- |
| Captura/sincronização | JPEG privado, photo_id, tenant, dispositivo, turno, seq, hashes, timestamps, fix GNSS, precisão, direção, velocidade e perfil da câmera; ACK idempotente. |
| Privacidade | Recebe original em quarentena; produz JPEG sem metadados sensíveis, digest, versão da política e estado de processamento. A aprovação registra versão e configuração do modelo de faces e placas. |
| Detecção | Recebe exclusivamente imagem tratada apta; retorna boxes normalizadas, classe permitida e confiança, com versão do modelo e hash do artefato. |
| Geolocalização | Recebe box, pose da câmera, perfil e qualidade GNSS; produz posição aproximada e incerteza. A coordenada da câmera é preservada como dado distinto. |
| Ocorrência | Associa observações por tenant, classe, posição, via, direção e tempo; histórico, revisão, prioridade, estado de reparo e evidências. |

Reutilizar as entidades photos, detections, occurrences e model_versions do R1. A alteração de contrato que se mostrar necessária deve sair em revisão versionada pelo integrador antes de os agentes dependentes implementarem. Registrar também cobertura da rota (segmentos percorridos e lacunas), pois ausência de detecção e ausência de captura são condições diferentes.

## 3. Estratégia de dados e modelos

- Manter taxonomia interna estável, com mapeamento documentado por dataset/versão. D40 no RDD2022 corresponde a pothole/buraco; demais classes de pavimento são candidatos de expansão. Arquivos de labels de versões antigas incluem classes adicionais. Nunca usar IDs numéricos como taxonomia universal.
- Para descarte irregular, coletar e anotar um conjunto local autorizado com exemplos positivos, negativos difíceis e revisão. O RDD2022 não contém essa classe como categoria-alvo. Evitar tratar lixo não anotado em imagens do RDD como negativo garantido ao treinar classes conjuntas. Usar treinamento separado por tarefa, ou perda mascarada por anotação, se a bancada justificar maior complexidade.
- No primeiro ensaio, comparar um detector de pavimento e um detector de descarte com dados autorizados, respeitando as duas classes do MVP. Avaliar famílias e runtimes candidatos do R1; escolher modelo, inferência CPU/GPU e configuração com base em qualidade, latência, RAM e custo/km medidos.
- Separar dados de treino, validação e teste por rota/segmentos, turno e conjuntos de frota independentes quando viável. Reservar uma rota e um dia de teste antes da otimização. Deduplicar frames semelhantes. Documentar a proporção de amostras sem anotação e condições adversas.
- Registrar no manifesto origem, data/versão, hash dos dados e pesos, licença aplicável, split e métricas por classe. Há divergência documental sobre RDD2022 entre [README do projeto](https://github.com/sekilab/RoadDamageDetector) (CC BY-SA 4.0) e [registro Figshare](https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547) (CC BY 4.0). Confirmar licença e obrigações antes de baixar, redistribuir, treinar ou publicar derivados para o produto; usar fixtures próprias até essa confirmação. Código, datasets, pesos e mídia têm origem e licença próprias. O [README do EgoBlur](https://github.com/facebookresearch/EgoBlur#license) informa Apache-2.0 para o modelo; verificar o artefato escolhido e os termos efetivamente associados a ele.
- Para dependências, registrar atribuição e licenças. A política desta fase é implementar nossos módulos a partir dos padrões observados, deixando importação direta de código para revisão individual. Imagens do ecossistema KartaView têm condições próprias; o produto não depende de contas, uploads públicos ou serviços da plataforma KartaView.

### 3.1. Candidatos adicionais do Hugging Face

Em 2026-12-22, foram consultados os cards, os metadados reais de arquivos e os CSVs de treinamento dos dois modelos. São candidatos à bancada T04. As métricas a seguir são reportadas pelos autores ou lidas de seus registros; nenhuma inferência foi executada pelo Lupa do Asfalto.

| Modelo e revisão fixa | Evidência | Prioridade de avaliação |
| --- | --- | --- |
| [pothole-detection-yolov8](https://huggingface.co/vinothvikas1987/pothole-detection-yolov8/tree/b001687443175e43442f63bef4691c3546629def) | YOLOv8s e arquivos best.pt (67.138.753 bytes), best.onnx (44.752.195 bytes), best.torchscript (44.909.102 bytes). O YAML confirma 5 classes, Pothole no índice 3. O card relata mAP50 de 0,782, precisão 0,706 e recall 0,740 para buraco. | Comparar primeiro o ONNX em CPU e GPU após aprovação de procedência/licença; calibrar limiar do output de buraco em imagens locais. |
| [Road_Damage_Object_Detection](https://huggingface.co/nsr51324/Road_Damage_Object_Detection/tree/65f582091e2e5d1e410fc2c450a5caffd6fc2122) | Card relata YOLOv8n, v10n e 11n em mesmo split de 7 classes, mAP50 de 0,3936, 0,3694 e 0,3344, respectivamente. Os arquivos reais têm múltiplas execuções e pesos de tamanhos diferentes. | Avaliar opções leves somente após identificar a taxonomia, o arquivo de pesos e o run que correspondem a cada modelo. |

**Validação documental:** o [CSV do primeiro modelo](https://huggingface.co/vinothvikas1987/pothole-detection-yolov8/blob/b001687443175e43442f63bef4691c3546629def/assets/results.csv) contém 76 épocas e, na última, precisão global 0,66197, recall 0,58278, mAP50 0,62851 e mAP50-95 0,34463. São próximos dos números globais do card. O [data.yaml](https://huggingface.co/vinothvikas1987/pothole-detection-yolov8/blob/b001687443175e43442f63bef4691c3546629def/data.yaml) confirma o mapeamento 3 → pothole. A ficha informa limitações em chuva, noite e trincas finas. O recorte de dados utilizado não foi reproduzido.

No segundo repositório a [pasta de runs](https://huggingface.co/nsr51324/Road_Damage_Object_Detection/tree/65f582091e2e5d1e410fc2c450a5caffd6fc2122/runs/detect) contém o seguinte:

| Run | best.pt em bytes | Última época no CSV | mAP50 nessa época |
| --- | ---: | ---: | ---: |
| yolov8_road | 24.499.811 | 3 | 0,12502 |
| yolov8_road-2 | 6.251.882 | 50 | 0,39309 |
| yolov10_road | 5.756.474 | 50 | 0,36944 |
| yolov11_road-2 | 5.471.386 | 27 | 0,32639 |

O run explicitamente indicado para YOLOv8 no card é yolov8_road, mas o histórico de 50 épocas está em yolov8_road-2. A versão principal de YOLO11 não aparece com best.pt nos metadados consultados. O notebook mencionado no card não apareceu na lista de arquivos dessa revisão. Os CSVs da última época podem diferir das métricas do checkpoint selecionado. É obrigatório verificar associação entre modelo, peso, labels e resultado antes de atribuir as métricas a um arquivo específico. A origem do conjunto Roboflow e a taxonomia exata das sete classes ficaram pendentes.

**Licenças e cadeia de fornecimento:** o primeiro card declara Apache-2.0 e o segundo MIT. Ambos empregam a família Ultralytics e checkpoints de origem externa. A [política de licenciamento publicada pela Ultralytics](https://www.ultralytics.com/license) apresenta AGPL-3.0 e licença Enterprise para implantação proprietária. Antes de usar em produto privado, confirmar os direitos do runtime, pré-treino, pesos ajustados, datasets e forma de distribuição. A conversão ONNX não resolve sozinha as obrigações do modelo original. Manter também a avaliação de alternativas com licença adequada do R1. Não executar scripts, notebooks ou ambientes virtuais dos repositórios. Carregar pesos permitidos em ambiente isolado com dependências fixadas; checkpoints PyTorch e TorchScript de terceiros devem ser tratados como artefatos potencialmente executáveis. Preferir formato de inferência verificado, validar hashes e estrutura e impor limites de recursos. Nenhum peso foi baixado nesta revisão.

**Protocolo para seleção:** testar os dois candidatos elegíveis e uma alternativa licenciada com o mesmo conjunto independente de imagens tratadas, resolução, política de threshold e hardware de referência. Informar latência p50/p95, memória, precisão/recall de buracos em imagens e por ocorrência, falsos positivos/km e custo/km. Separar mAP, precisão e recall de box dos indicadores de ocorrência na rua. O melhor resultado do card não determina o melhor detector local. A bancada deve escolher um candidato por critérios do R1 e documentar os motivos; nenhuma implantação comercial antes das verificações de licença e privacidade.


### 3.2. Reaproveitamento dos testes e amostras já existentes

As listagens dos arquivos confirmam que os autores disponibilizam resultados úteis. O primeiro projeto tem [assets](https://huggingface.co/vinothvikas1987/pothole-detection-yolov8/tree/b001687443175e43442f63bef4691c3546629def/assets) com CSV de treinamento, visualização da distribuição de labels e três imagens compostas de batches de treino. O segundo tem, entre outros, [val](https://huggingface.co/nsr51324/Road_Damage_Object_Detection/tree/65f582091e2e5d1e410fc2c450a5caffd6fc2122/runs/detect/val), val-2, val-3 e yolov8_road-2, com matrizes de confusão brutas e normalizadas, curvas precision-recall, precisão, recall e F1, e pares visuais val_batch0/1/2_labels.jpg e val_batch0/1/2_pred.jpg. A consulta de metadados não confirmou o dataset original completo de teste e suas anotações individuais em nenhum dos dois modelos. Os pares visuais podem orientar a análise de erros; não contêm necessariamente boxes e scores numericamente recuperáveis com precisão.

Transformar esse material em uma trilha de benchmark e regressão, preservando procedência e revisão.

1. Catalogar CSVs, configurações, métricas, curvas, matrizes e figuras de resultados por modelo/run/split/commit. Registrar links, formato, licença, hash quando adquirido e quais conclusões cada artefato permite. Não comparar execuções com datasets diferentes como ranking direto.
2. Identificar nas amostras autorizadas acertos, falsos positivos e negativos. Um acerto de detecção (TP) exige correspondência de classe e IoU com uma anotação; uma previsão indevida ou duplicada é FP, e uma anotação não detectada é FN segundo a regra de matching escolhida. Para negativos, incluir imagens comprovadamente sem alvo e falsos candidatos frequentes como remendos, sombras, tampas, poças e juntas. TN por imagem é possível quando a imagem anotada sem alvo e a saída permanecerem negativas; não inferir TN contando pixels.
3. Conseguir os arquivos fonte e anotações completas quando permitidos, preservando o split original. Criar manifesto com source_revision, run_id, sample_id, split, classe, ground_truth, prediction, score, IoU, resultado e license_ref quando disponíveis. Conferir exemplos manualmente. Marcar itens sem dado verificável como evidência qualitativa, sem inventar coordenadas ou classes.
4. Reutilizar casos licenciados ou construir fixtures sintéticas equivalentes para regressões do adaptador e pós-processamento. O relatório deverá distinguir teste de contrato com boxes conhecidos, regressão sobre dados de referência, validação local e teste de campo. Toda incorporação de imagem de rua deve cumprir a política de privacidade e acesso do R1.
5. Preservar dados de referência e a rota brasileira independente sem sobreposição com dados de treino, ajuste de thresholds ou seleção de modelo. Calcular novamente métricas só quando o conjunto de avaliação e o modelo puderem ser reproduzidos. Usar resultados públicos como baseline histórico enquanto isso. O gate de piloto mede o fluxo completo com nossas câmeras, mascaramento, amostragem, GNSS e associação de ocorrências.

Esse aproveitamento reduz o custo de preparar a bancada e orienta as primeiras correções. A entrega T04 deve incluir inventário de regressões reutilizáveis, relatório de divergências e métricas reproduzidas onde houver autorização e artefatos suficientes. Nenhuma imagem, curva renderizada ou peso externo foi copiado para o repositório nesta revisão.


## 4. Prova de captura e privacidade

**Captura:** iniciar e encerrar turno com a interface do app; câmera e GNSS no serviço foreground previsto no R1, sem interação do motorista ao dirigir. Vincular fix temporalmente à captura, validar idade/precisão do fix, salvar arquivo atomicamente e manter fila durável até ACK. Persistir contadores de rejeição por tempo, precisão, qualidade, espaço e velocidade. Recuperar após queda, desligamento, timeout pós-gravação e rede intermitente. Configurar teto de disco e alerta.

**Amostragem:** usar captura densa de referência autorizada, com pontos de partida variados, e reamostrar as mesmas rotas a 5, 10 e 20 m. Medir recall de ponta a ponta, qualidade de imagem, taxa de captura aceita, cobertura, volume e custo. No cenário R1 de cinco veículos × 80 km × 22 dias, 400 KB/foto, o tráfego estimado seria 704, 352 e 176 GB/mês respectivamente; tamanhos reais e política de retenção determinarão custo de armazenamento.

**Privacidade:** comparar uma configuração EgoBlur Gen2 e outra alternativa elegível em frames Android. Os modelos Aria foram concebidos para câmeras específicas, então calibrar em cenas com placas brasileiras/Mercosul, motocicletas, capacetes, pessoas pequenas, chuva, noite e movimento. Testar expansão de região e ocultação opaca onde apropriado. Diferenciar resposta vazia válida de erro de inferência. Se detector obrigatório falhar, imagem inválida ou versão não aprovada, manter bloqueio de publicação e política R1 de quarentena. No piloto, revisar evidência tratada antes de exibição ao público ou usuários operacionais. Não liberar original para o painel. Remover EXIF e limitar logs e acesso. Utilidade do detector deve ser medida sobre as imagens tratadas; comparar alternativas de máscara usando fixtures conformes.

**Geolocalização e associação:** manter foto, observação e ocorrência separadas; validar pontos controlados, direção da câmera e incerteza. Investigar map matching como apoio de contexto viário, sem forçar ocorrência para a via mais próxima. Usar teste de buracos adjacentes, buraco observado várias vezes, lados opostos da via e reaparecimento depois de encerrado. Só encerrar ordem mediante evidência/revisão definida no R1.

## 5. Escopo e critérios de bancada

Os números abaixo são metas propostas do R1, nunca resultado observado.

| Verificação | Aceite |
| --- | --- |
| Captura e sincronização | ≥95% das capturas elegíveis persistidas e enviadas; nenhum ACK indevido ou perda no ensaio de interrupções e retries. Reportar também cobertura e rejeições. |
| Pavimento | Precisão ≥80% e recall ≥60% por buraco, no teste independente, com recall de ponta a ponta e métricas por cenário. |
| Descarte irregular | Conjunto próprio autorizado e métricas separadas; definir limiar de piloto com revisão de ocorrências e prevalência/custo. |
| Privacidade | Zero placas/rostos legíveis nas 500 imagens auditadas, reportar composição e condições da amostra; isso é um critério empírico, sem garantia absoluta de anonimização. Falha impede acesso. |
| Localização | Mediana ≤5 m e P90 ≤12 m para pontos elegíveis, ao menos 30 pontos controlados, com taxa de elegibilidade divulgada. |
| Associação e segurança | Ensaios de repetição e proximidade, sem vazamento entre tenants, nenhuma referência direta a raw no painel ou exportação, todos os estados e versões auditáveis. |
| Operação | Registrar segundos por imagem, latência até ocorrência, pico de memória, custo/km e custo por ocorrência confirmada, taxa de falsos positivos e de revisões. |

## 6. Distribuição das tarefas e sequência

| Marco R1 | Complemento desta revisão | Entregável |
| --- | --- | --- |
| T00 — integrador | Verificar frota e finalidade, documentação de tratamento de imagens, disponibilidade de dados, licenças e critérios de aprovação. Aprovar escopo da prova. | ADR de referências, manifestos e registro comercial. |
| T01 — API/dados | Congelar contratos e versão dos artefatos; explicitar estado de privacidade, cobertura e incerteza. | OpenAPI, schema, fixtures e testes de contrato. |
| T02 — Android | Aplicar os padrões KartaView de persistência por sequência, captura/GNSS e upload com retomada. | App e teste de recuperação em aparelho físico. |
| T03 — ingestão | Fila idempotente, quarentena, transições e storage. | Integração com fixtures, testes de falhas e isolamento. |
| T04 — IA/privacidade | Comparar redatores e detectores, calibrar dados, registrar condições e desempenho. | Manifestos, métricas, amostras tratadas e relatório de bancada. |
| T05 — geospatial | Estimativa de localização, cobertura, associação e dedup. | Relatório por rota, localização e regressões PostGIS. |
| T06/T07 — produto | Revisão, ordens, painel geográfico e prova de reparo; estados e evidência. | Fluxo integrado testado com dados sintéticos/permitidos. |
| T08/T09 — integração/QA | Reanalisar os caminhos críticos com privacidade, segurança, performance e custos. | Checkpoint piloto e decisão de prosseguir baseada em evidências. |

T02, T03 e a bancada T04 podem avançar em paralelo depois do contrato de T01, dentro das condições de aprovação do R1. T05 pode começar calibração com fixtures enquanto o motor é comparado. T06/T07 dependem da estabilidade dos contratos de ocorrência. A priorização do piloto, equipe, estimativa geral e condições de aprovação permanecem as do R1.

## 7. Instrução de retomada para os agentes

Leia R1, este complemento e o handoff. Confirme o checkout, revisão, licenças, dados e tarefas existentes. Inicie pelo primeiro gate pendente. Preserve as entregas já feitas. Execute os ensaios da fase com o mesmo conjunto congelado para comparar alternativas; registre comandos, versões, métricas, falhas, custo e limites. Proponha alterações dos contratos ao integrador antes de modificar interfaces compartilhadas. A integração só avança com revisão cruzada do trabalho por agente e com os critérios de aceite pertinentes comprovados. A decisão de seleção de modelos permanece pendente até a bancada real.
