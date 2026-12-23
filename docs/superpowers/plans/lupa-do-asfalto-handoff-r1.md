# 🧠 AI Brain: Handover de Contexto

**Projeto:** Lupa do Asfalto — plano de engenharia R1  
**Destinatário:** agente integrador e agentes especializados  
**Arquivo de referência:** E:/PROJETOS/lupa-do-asfalto/docs/superpowers/plans/lupa-do-asfalto-r1.md

## 🎯 Objetivo

Retomar o planejamento e, conforme os marcos de aprovação, construir um sistema municipal de zeladoria por imagens capturadas em rotas de veículos que já circulam na cidade. O produto deve identificar buracos e descarte irregular, associar múltiplas observações a uma única ocorrência, apresentar o mapa e permitir revisão humana, encaminhamento, registro e verificação de reparo. A primeira entrega técnica deve comprovar fidelidade dos dados, privacidade e viabilidade operacional em rota independente, antes da ampliação do produto.

## 🛑 Regras e parâmetros definidos

- Leia integralmente o plano R1 e os AGENTS.md aplicáveis antes de alterar arquivos. O plano contém decisões, contratos, estrutura alvo de código, testes e dependências T00–T09.
- Use o disco de dados E: nesta revisão, pois J: estava indisponível. Confirme o caminho físico e espaço, inclusive links e junctions. Ambientes, checkouts, builds, dependências e temporários do projeto ficam fora de C:. Se já existir outro checkout legítimo, preserve seu estado.
- A primeira fase comercial dura três semanas e exige diligência de mercado, comprador e operador identificados, condições contratuais e compromisso documentado. Em T00, comece pelo trabalho de planejamento verificável. Se Theo autorizar explicitamente uma prova técnica antes do gate, limite-a a fixtures sintéticas e coletas legitimamente autorizadas, com riscos e critérios registrados. Não alegue aprovação comercial sem evidência.
- Stack proposta: Kotlin/CameraX/Room/WorkManager, FastAPI/Pydantic/SQLAlchemy/Alembic, PostgreSQL/PostGIS, S3 privado, worker Python transacional, visão computacional avaliada em bancada, React/TypeScript/MapLibre. Adote as versões documentadas e fixadas depois de verificar compatibilidade e licenças.
- Capture por distância de forma auditável, com persistência offline e envio idempotente. Preserve a identidade de foto, dispositivo, turno e tenant. Separe o GPS da câmera da localização estimada do objeto e registre a incerteza.
- Raw em quarentena com retenção limitada. O artefato veiculado e usado para detecção deve passar por anonimização e validação. Em falha de privacidade, interrompa o fluxo da imagem. Isole tenants em API, banco, storage, jobs e logs.
- Use dados sintéticos em testes automatizados. Dados de campo exigem finalidade e base legal documentadas, autorização do controlador, política de acesso e retenção. Mídia de ruas, credenciais, logs pessoais e pesos sem licença aprovada ficam fora do repositório. A publicação e o acesso de terceiros exigem autorização específica.
- Implemente apenas o necessário para os critérios do marco ativo. Siga RTK, Ponytail (YAGNI e revisão do diff) e Graphify (ler graphify-out/GRAPH_REPORT.md ao iniciar repo existente; gerar com graphify update . quando ausente; manter graphify-out/ fora do git). Use worktrees/branches isoladas se ocorrer execução paralela.
- Prove resultados com comandos, testes, logs minimizados, relatórios e checksums quando pertinentes. Os limiares são metas de aceite, e não resultados observados. Não ajuste dados de teste para favorecer algoritmo.
- O integrador é dono dos contratos, merges, gates e decisões ADR. Agentes executores têm propriedade de arquivos delimitada e precisam coordenar mudanças na OpenAPI e migrations antes de editá-las.

## 💾 Estado atual (o que já foi feito)

- Plano do negócio recebido de Theo e consolidado em R1. Elaborados fluxo de dados, schema, API inicial, regras de segurança/privacidade, arquitetura Android, processamento, geolocalização, deduplicação, operação municipal e plano de qualidade.
- Foram consultadas referências públicas de Android, PostGIS, isolamento de tenants, modelos, LGPD e mercado municipal. O R1 registra links e limitações.
- Repositório privado criado em https://github.com/theobarros22/lupa-do-asfalto. A referência local é E:/PROJETOS/lupa-do-asfalto; confirme a branch e o commit atual com git status e git log antes de iniciar. O [complemento R1.1](lupa-do-asfalto-integracao-referencias-r1.md) registra os quatro repositórios de referência, os dois modelos Hugging Face, decisões técnicas, licenças pendentes e critérios de bancada. Não há código funcional produzido, pesos escolhidos, piloto contratado, ensaio de rua ou benchmark executado. A aprovação comercial, dados licenciados, equipamento e custos reais seguem pendentes.
- Nesta revisão, os documentos ficam em E:/PROJETOS/lupa-do-asfalto/docs/superpowers/plans/. Preserve-os como baseline.

- Base de avaliação R1.2 em [benchmarks/reference](../../../benchmarks/reference/README.md): cinco históricos de treino, 39 gráficos, 18 pares visuais referenciados e dez casos sintéticos. Em T01, usar os casos para validar o avaliador; em T04, confrontar os indicadores de origem com uma bancada independente licenciada. Leia o índice e verifique os hashes antes de usar.

## 🚀 Próxima ação (para o agente receptor)

**Agente integrador, inicie agora por T00 e organize os agentes.**

1. Use o repositório privado existente https://github.com/theobarros22/lupa-do-asfalto na branch main. Prefira o checkout E:/PROJETOS/lupa-do-asfalto quando disponível. Valide git status --short --branch, git log -1 e git remote -v. Leia README, o plano R1, o complemento R1.1 e AGENTS.md aplicáveis. Rode Graphify conforme as regras de Theo e registre a revisão base efetiva, a fase e as decisões pendentes. Preserve alterações em andamento; utilize worktrees no disco de dados se houver outros agentes executando.
2. Faça a revisão de viabilidade comercial, privacidade/contratação, equipamento e licenças descrita em T00. Congele os resultados com fontes, datas e status. Gate 0 continua pendente até evidência de aprovação ou autorização expressa para um ensaio técnico delimitado.
3. Após gate 0 ou autorização de prova, coordene T01 para congelar a primeira OpenAPI, taxonomia, migrations e fixtures sintéticas. Exija os testes básicos do contrato e do isolamento de tenants, antes de trabalho independente no mesmo contrato.
4. Distribua T02–T05 em paralelo assim que os respectivos contratos estiverem prontos. Priorize a bancada de captura Android e o caminho completo foto → anonimização → detector → coordenada com incerteza → ocorrência. O painel pode avançar com mocks durante a construção da API.
5. Integre T06–T08 em ordem de dependência e só leve T09 a operação mediante os critérios de aprovação do R1. Revalide resultados do trabalho de cada agente e seus efeitos nos demais componentes.

### Prompt de acionamento para cada agente

**A1 — Android/Campo**  
Você é responsável por T02 e pela bancada de coleta. Leia as seções 2–5 e T02. Proponha kit e matriz de ensaio, implemente captura por distância com câmera em turno explicitamente iniciado, GPS e precisão do ponto, spool persistente e sincronização idempotente após T01. Teste sem rede, reboot, espaço baixo, interrupção da câmera e token revogado. Entregue APK debug local, relatório de testes, alterações listadas e limitações. Coordene contrato de dispositivo/foto com A2.

**A2 — API/Dados**  
Você lidera T01, T03 e T06. Congele schema PostGIS, isolamento de tenant, OpenAPI, ingestão idempotente, fila com lease, versões de ocorrência e reprocessamento. Valide concorrência, repetição de envio, falha entre gravação do objeto e banco, permissões e recuperação. Entregue migrations, OpenAPI versionada, serviço, testes de integração reais e instruções reproduzíveis. Mudança de contrato exige revisão do integrador.

**A3 — Visão computacional**  
Você lidera T04 e a calibração de T05. Leia o complemento R1.1, incluindo a verificação dos modelos Hugging Face. Compare EgoBlur e outro redator elegível; para pavimento, compare os dois candidatos adicionais com pelo menos uma alternativa licenciável do R1. Confirme as licenças de runtime, pesos e datasets, taxonomia por versão, SHA-256, associação peso/run e pré/pós-processamento. Separe rotas em treino/validação/teste e avalie vazamento visual, desempenho e classificação por classe. Antes de preparar novos testes, inventarie os CSVs, matrizes, curvas e pares de imagens de validação já publicados, conforme seção 3.2 do R1.1. Aproveite TP, FP, FN e negativos confirmados como casos de regressão quando a anotação e a licença permitirem. Marque evidência visual sem dados individuais como qualitativa. Preserve um teste brasileiro independente. Use arquitetura YOLO apenas após revisão das condições de licença da Ultralytics para o produto. Evite executar scripts de terceiros e carregue artefatos permitidos em isolamento. Use dados sintéticos e datasets permitidos no início. Entregue código reproduzível, pesos externos com licença/hash, tempos de processamento, métricas e amostras permitidas. Coordene os limites de ingestão e artefatos com A2 e A6.

**A4 — Geodados/Fluxo**  
Você lidera T05 e as regras de T06. Implemente localização com qualidade e incerteza explícitas, associação espacial/temporal, trilha de decisão e agrupamento reversível. Assegure que ocorrências próximas distintas permaneçam distinguíveis e que reaparecimentos após reparo sejam tratados pela regra do R1. Entregue módulo, migrations coordenadas e regressões em casos difíceis e de isolamento por município.

**A5 — UI/UX**  
Você lidera T07. Prepare wireframes e mocks do contrato: turno/saúde do dispositivo quando pertinente, mapa, fila de revisão, detalhe com foto tratada e incerteza, responsável, histórico, antes/depois e fechamento. Implemente painel responsivo, estados de erro e permissões. Entregue interface, testes de fluxo Playwright, capturas sintéticas e documentação. Integre após T06.

**A6 — Segurança/QA/Infra**  
Você lidera a matriz de ameaças, CI e T08. Valide isolamento de tenants, autenticação de dispositivos e usuários, revogação, validação de upload, URLs temporárias, quarentena e exclusão, backup/restore, métricas, logs e rollback. Execute testes adversariais em ambiente de ensaio, usando dados de teste. Revalide as entregas dos outros agentes, registre problemas com reprodução e não atribua conformidade jurídica apenas pela existência de controles técnicos.

### Revisão cruzada e checkpoints

Cada agente deve entregar branch/commit, com documentos e hashes verificáveis quando pertinente, lista de arquivos, resumo de decisões/ADRs, comandos efetivamente executados com resultados, riscos, tarefas pendentes e evidências de aceite. O integrador revisa código e contratos, exige correção de defeitos, executa o ambiente real de integração e documenta a segunda passada. Só avance quando o critério T correspondente estiver demonstrado.

Salve checkpoints em docs/checkpoints/ organizados por fase e tarefa. Inclua commit base, commits incorporados, ambiente, comando de retomada, evidências, falhas, responsável e próximo passo. Respeite o estado de tarefas já iniciadas pelo usuário ou por outros agentes.

O primeiro retorno ao Theo deve informar o estado encontrado, qual tarefa pôde começar e seus impedimentos concretos. Continue as atividades que estiverem autorizadas e desbloqueadas.
