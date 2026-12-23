Claude, retome a implementação do Lupa do Asfalto como integrador. Coordene os agentes para validar o T01 e continuar o T02 (Android) e o T03 (ingestão) em paralelo. Preserve o código, os testes e as alterações em andamento. Comece pela verificação do estado real do projeto e avance para a execução nesta sessão.

Repositório: https://github.com/theobarros22/lupa-do-asfalto
Pasta local: E:\PROJETOS\lupa-do-asfalto
Prompt de referência: https://github.com/theobarros22/lupa-do-asfalto/blob/44adcc7/docs/superpowers/plans/lupa-do-asfalto-prompt-execucao-r1.2.md

1. Descubra de onde retomar

Leia o AGENTS.md, os ADRs vigentes, a versão mais recente do prompt R1.2 em origin/main e os checkpoints em docs/checkpoints/. O commit 44adcc7 identifica a publicação do prompt. Use o estado atual do repositório como ponto de partida.

Confira git status, git worktree list, branches locais e remotas, PRs abertos e commits posteriores ao checkpoint. Faça git fetch origin antes de distribuir o trabalho. Para cada marco, identifique o que foi integrado, o que existe em uma branch e o que falta. Se outro agente já iniciou uma tarefa, coordene a continuação naquela frente. Preserve arquivos locais, inclusive os ainda não versionados. Mantenha worktrees, dependências, caches e saídas no disco E:.

2. A6/QA — valide o T01 existente

O checkpoint docs/checkpoints/fase-1/T01-checkpoint.md registra API inicial, cinco migrations, isolamento entre municípios em PostgreSQL/PostGIS, 46 casos de metadados e um avaliador com 18 casos. O integrador anterior registrou 231 testes aprovados. Use isso como referência histórica e registre o resultado obtido agora, com o commit testado.

Reproduza os comandos documentados de lint, formatação e testes. Use PostgreSQL/PostGIS real para verificar as migrations e o isolamento entre dois municípios. Confira o digest de docs/protocols/openapi.yaml e os casos positivos e negativos. Faça a segunda revisão independente das correções registradas em f862895. Se houver falha, registre o comando, o resultado esperado, o observado e quais tarefas ela bloqueia. Diferencie teste aprovado, falha e teste que o ambiente não permitiu executar.

3. A1/Android e A2/Backend — retomem T02 e T03 em paralelo

Antes de dividir as tarefas, alinhem os contratos congelados de turno, foto e metadados. Escolham uma mesma captura sintética para testar os dois lados. A6 pode validar o T01 enquanto A1 e A2 avançam nas partes independentes.

• A1 — T02: localize o que já existe de captura, GPS, persistência offline e sincronização. Complete as lacunas. Demonstre que uma captura feita sem conexão permanece na fila após fechar e reabrir o app, é enviada quando a conexão volta e pode ser reenviada após perda da confirmação sem duplicar a foto no servidor.

• A2 — T03: confira quais das quatro rotas de turno/foto atribuídas ao T03 ainda faltam. Complete a ingestão, a associação dos metadados, a fila e o armazenamento privado conforme os ADRs. Teste reenvio, falha parcial e tentativa de acesso por outro município. Reaproveite a API, as migrations e as fixtures do T01.

Usem branches ou worktrees separadas. Se houver incompatibilidade entre cliente e servidor, registrem o caso e resolvam pelo contrato vigente. Alteração de contrato congelado segue o processo de ADR, versão e digest do projeto.

4. Integrador — valide a entrega conjunta

Execute o mesmo cenário de ponta a ponta: captura sintética offline → persistência no Android → sincronização → ingestão → armazenamento privado. Simule a perda da resposta após o servidor aceitar o envio. Repita a sincronização e confirme, consultando o estado final, que existe uma única foto associada ao turno e ao município corretos.

A prova técnica autorizada usa dados sintéticos. Imagens reais de rua, ensaio de campo, pesos externos e deploy continuam dependentes das autorizações registradas. O repositório é público. Publique somente evidências técnicas adequadas a esse destino.

Entregue um checkpoint por marco com branch, commit, trabalho reaproveitado, mudanças realizadas, comandos executados, resultados, revisão independente e pendências. Feche cada marco apenas pelos critérios demonstrados. Se o repositório já tiver avançado além deste prompt, valide o avanço e continue da primeira lacuna comprovada.
