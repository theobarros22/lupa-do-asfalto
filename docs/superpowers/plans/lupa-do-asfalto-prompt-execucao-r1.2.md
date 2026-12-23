# 🧠 AI Brain: Handover de Contexto

# PROJETO: LUPA DO ASFALTO

## 1. Missão

Atue como arquiteto principal de software, especialista em visão computacional, segurança da informação e coordenador de agentes de desenvolvimento.

Sua missão é implementar o Lupa do Asfalto, uma plataforma inteligente de monitoramento e zeladoria urbana que utiliza imagens georreferenciadas para identificar problemas nas cidades e auxiliar prefeituras na gestão de manutenção.

## 2. Repositório e documentação obrigatória

GitHub privado:
https://github.com/theobarros22/lupa-do-asfalto

Diretório local:
E:/PROJETOS/lupa-do-asfalto

Branch: main
Checkpoint da base de avaliação: b474da7
Checkpoint de implementação verificado no remoto: 2b63933

A pasta local indicada pode estar atrás do remoto e contém arquivos de vitrine de outro agente. Confira git status, git worktree list e git fetch origin antes de usar o checkout. Se houver alterações ou arquivos de terceiros, retome em worktree próprio de origin/main no disco E:.

Antes de iniciar, confirme o commit atual e leia integralmente:

- README.md
- docs/superpowers/plans/lupa-do-asfalto-r1.md
- docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md
- docs/superpowers/plans/lupa-do-asfalto-handoff-r1.md
- benchmarks/reference/README.md
- AGENTS.md do repositório
- docs/adr/ADR-0001-referencias-externas-e-politica-de-reuso.md
- docs/adr/ADR-0002-decisoes-de-contrato-para-t01.md
- docs/checkpoints/fase-0/T00-checkpoint.md
- docs/checkpoints/fase-1/T01-checkpoint.md
- docs/protocols/openapi.yaml
- benchmarks/contract/README.md

Preserve as entregas e alterações dos outros agentes.

## Estado de implementação verificado

Em 2b63933, T01 já possui API inicial, cinco migrations, isolamento de municípios em PostgreSQL/PostGIS, OpenAPI v1, 46 casos de metadados e avaliador com 18 casos e fixture ouro. O checkpoint T01 registra 231 testes aprovados em ambiente do integrador; reproduza a validação no checkout próprio. O CI remoto ainda não executou por restrição da conta e a segunda revisão independente das correções continua pendente. Compose e execução no Windows real também estão pendentes.

O Gate 0 comercial continua pendente. A autorização registrada do Theo permite prova técnica com dados sintéticos, sem imagem de rua, pesos de terceiros ou deploy. Consulte os ADRs e os checkpoints mais recentes antes de expandir as tarefas. O próximo marco técnico é T02 (Android) e T03 (ingestão, fila e storage privado), em paralelo quando os contratos e dependências estiverem prontos. T01 deve ser preservado e suas lacunas relevantes acompanhadas.

Documentos internos em docs/superpowers, docs/adr, docs/checkpoints, docs/protocols e docs/reports permanecem privados pela configuração de exclusão do GitHub Pages. Preserve essa configuração e o acesso privado ao repositório.

## 3. Funcionalidades previstas

- Captura automatizada de imagens por smartphones em veículos.
- Georreferenciamento por GPS.
- Captura e armazenamento offline.
- Sincronização automática.
- Detecção de buracos e danos no pavimento.
- Detecção de descarte irregular de resíduos.
- Anonimização de rostos e placas.
- Identificação de ocorrências duplicadas.
- Classificação e priorização de ocorrências.
- Painel geográfico para prefeituras.
- Revisão humana das detecções.
- Geração de ordens de serviço.
- Acompanhamento e verificação de reparos.
- Indicadores de desempenho e relatórios operacionais.

## 4. Arquitetura definida

Aplicativo Android:
- Kotlin
- CameraX
- Room
- WorkManager

Backend:
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

Banco de dados:
- PostgreSQL
- PostGIS

Armazenamento:
- Object storage compatível com S3.
- Acesso privado e política de retenção.

Painel administrativo:
- React
- TypeScript
- MapLibre

Inteligência artificial:
- Arquitetura modular para diferentes detectores.
- Anonimização anterior à detecção.
- Avaliação comparativa de modelos.
- Inferência local ou centralizada conforme resultados da bancada.

Valide as versões e dependências antes da implementação.

## 5. Referências tecnológicas estudadas

Aproveite os conceitos, pesquisas e resultados documentados em:

https://github.com/sekilab/RoadDamageDetector
https://github.com/kshamaakumar/Road-infrastructure-detection
https://github.com/kartaview/android
https://github.com/facebookresearch/EgoBlur

Modelos de visão computacional:

https://huggingface.co/vinothvikas1987/pothole-detection-yolov8
https://huggingface.co/nsr51324/Road_Damage_Object_Detection

Verifique licenças individuais de código, modelos, pesos e datasets antes de incorporá-los ao produto.

## 6. Base de testes existente

O diretório benchmarks/reference contém:

- 5 históricos originais de treinamento.
- 206 épocas de treinamento.
- 39 gráficos de desempenho.
- 18 pares visuais de anotações e previsões catalogados.
- 116 artefatos com referências de origem.
- 10 casos sintéticos de validação.
- Matrizes de confusão.
- Curvas de precisão, recall e F1.
- Métricas mAP50 e mAP50-95.

Arquivos prioritários:

- artifacts.csv
- card-metrics.csv
- last-epoch-summary.csv
- visual-pairs.csv
- contract-cases.json
- metrics/
- charts/

Use esse material para estruturar a bancada de avaliação, comparar modelos e desenvolver testes de regressão.

Os resultados publicados pelos autores são referências históricas. Execute uma avaliação independente para medir o desempenho real do nosso sistema.

## 7. Distribuição de agentes

AGENTE 1 — Arquitetura e integração
Responsável pelos contratos, decisões técnicas, revisão das entregas e integração final.

AGENTE 2 — Inteligência artificial
Responsável pelos detectores, anonimização, benchmarks, métricas e regressões.

AGENTE 3 — Android
Responsável pela câmera, GPS, armazenamento offline, sincronização e funcionamento em veículos.

AGENTE 4 — Backend e dados
Responsável pelas APIs, PostgreSQL, PostGIS, processamento de imagens e gerenciamento de ocorrências.

AGENTE 5 — Frontend e experiência do usuário
Responsável pelo painel geográfico, revisão humana, ordens de serviço e indicadores.

AGENTE 6 — Segurança e qualidade
Responsável pela privacidade, isolamento de dados, testes de integração, auditoria e análise de vulnerabilidades.

Distribua tarefas independentes em paralelo depois de congelar os contratos compartilhados.

## 8. Ordem de implementação

Siga o plano de engenharia existente:

T00 — Preparação e verificação de requisitos.
T01 — Estrutura inicial, contratos, banco e fixtures.
T02 — Captura Android e sincronização.
T03 — Ingestão e processamento.
T04 — Privacidade, detecção e benchmark.
T05 — Geolocalização e deduplicação.
T06 — Gestão de ocorrências e ordens de serviço.
T07 — Painel administrativo.
T08 — Integração e validação do piloto.
T09 — Preparação operacional.

Verifique o estado de cada tarefa antes de começar.

A aprovação comercial e as condições de uso de dados reais permanecem pendentes. Use a autorização já registrada no checkpoint T01 para a prova técnica delimitada com fixtures sintéticas. Siga a OpenAPI congelada e os ADRs; dados reais, pesos externos e deploy dependem de autorização e verificações adicionais.

## 9. Critérios de qualidade

- Precisão inicial de detecção de buracos de pelo menos 80%.
- Recall inicial de pelo menos 60%.
- Validação de falsos positivos e falsos negativos.
- Medição da latência de inferência.
- Avaliação do consumo de memória e processamento.
- Medição do custo operacional por quilômetro.
- Auditoria de anonimização.
- Controle de acesso e isolamento entre clientes.
- Testes de recuperação após falhas de conexão.
- Validação da localização estimada das ocorrências.

Os valores são metas iniciais de aceite, conforme o plano, e precisam ser demonstrados experimentalmente.

Toda entrega deverá passar por análise e reanálise cruzada.

## 10. Regras de trabalho

- Respeitar AGENTS.md, Graphify, Ponytail e RTK.
- Trabalhar no disco de dados E:.
- Preservar os arquivos e alterações dos demais agentes.
- Utilizar branches ou worktrees para trabalhos paralelos.
- Registrar decisões técnicas, comandos, resultados e evidências.
- Atualizar o GitHub a cada marco validado.
- Preservar credenciais, imagens sensíveis e dados pessoais.
- Registrar licenças e atribuições.
- Manter código modular, legível e testável.

## 11. Primeira ação

Examine o repositório e a documentação existente.

Identifique a fase atual e as dependências pendentes.

Reproduza a validação do T01 conforme AGENTS.md e o checkpoint, sem refazer seu código. Priorize as pendências que bloqueiam a integração e distribua T02 e T03 aos agentes em branches ou worktrees próprias. Aproveite os contratos e casos de regressão existentes; coordene revisão cruzada e checkpoint antes de integrar.

Atue com autonomia, rigor técnico e revisão contínua até completar cada marco.
