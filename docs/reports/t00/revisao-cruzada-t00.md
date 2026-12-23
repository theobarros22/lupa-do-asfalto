# Revisão cruzada do T00

- **Tarefa:** T00, segunda passada
- **Agente:** revisor independente (não participou das entregas), consolidado pelo integrador
- **Status:** CONCLUÍDA. Defeitos dos agentes registrados e **abertos**; defeitos do integrador corrigidos.
- **Data:** 2026-12-22
- **Commit base:** bad80f6

## 1. Resultado

Nenhuma entrega foi reprovada. Todas ficaram **aprovadas com ressalvas**. Não foi encontrado código de produto, afirmação de aprovação comercial nem meta apresentada como resultado medido.

Os defeitos que pesam são de coerência entre agentes e de desenho do isolamento por município. Nenhum deles impede fechar a parte de engenharia do T00, porque todas as entregas são propostas não congeladas. **Todos precisam de decisão antes de congelar o contrato no T01.**

Limites da revisão:

- O revisor leu os arquivos, não as mensagens de devolução dos agentes. A conferência do formato do R1 §8 foi feita pelo integrador.
- A entrega do A3 não entrou nesta passada, porque foi concluída depois do início da revisão. O integrador conferiu apenas escopo, arquivos e a lista de itens não verificados.
- As branches foram integradas em `t00/preparacao` durante a revisão, e não depois dela como o R1.1 §7 pede. Os arquivos integrados são idênticos aos revisados. A publicação em `main` só ocorreu depois da revisão.

## 2. Defeitos por entrega

Severidade: **I** importante, **m** menor. Nenhum bloqueante.

### A1, kit e matriz de ensaio

| ID | Sev. | Defeito | Correção sugerida |
| --- | --- | --- | --- |
| A1-1 | I | O caso DG16 não distingue as duas implementações possíveis do gate: "capturar" sai nos dois casos. | Usar um segundo fix a 30 m ao norte e escrever o resultado esperado. |
| A1-2 | m | A tolerância de 0,05 m dentro do gate baixa o limiar para 19,95 m, contra "≥ 20 m" do R1. | Ajustar a coordenada do par e deixar a tolerância só no teste. |
| A1-3 | m | Velocidade mínima escrita como 1,3889 m/s, que é 5,00004 km/h. Falta caso no limiar exato. | Definir como 5/3,6 e acrescentar o caso. |
| A1-4 | m | Resolução mínima 1920×1080 atribuída ao R1, onde só aparece em exemplo sintético. | Rotular como proposta. |
| A1-5 | m | Lista de motivos de descarte sem "qualidade" e diferente da de A2 e A5. | Lista fechada única. |
| A1-6 | m | 401 leva direto a novo cadastro, mas token expirado também é 401. | Tentar renovar o token antes. |

### A2, OpenAPI e schema

O YAML valida e contém exatamente as 15 rotas do R1 §3.

| ID | Sev. | Defeito | Correção sugerida |
| --- | --- | --- | --- |
| A2-1 | I | Com `FORCE ROW LEVEL SECURITY`, a função que reserva jobs enxergaria zero jobs. | Papel dedicado para a reserva, com política própria ou exceção registrada em ADR. |
| A2-2 | I | Para descobrir o município é preciso ler tabelas que o RLS bloqueia antes de haver contexto. Usuário com vínculo em dois municípios fica sem regra. | Definir as funções de resolução. Sugestão: um município por usuário no MVP. |
| A2-3 | I | Os privilégios listados não sustentam a máquina de estados. | Matriz de privilégios por tabela, coluna e papel. |
| A2-4 | I | Pedidos de A1, A4 e A5 não estão no YAML nem nas propostas de alteração. | Abrir proposta ou responder "fora da v1" a cada um. |
| A2-5 | m | A proteção contra fórmula no CSV atinge latitude e longitude negativas, que é todo o Brasil. | Aplicar só a colunas de texto livre. |
| A2-6 | m | `request_id` nomeia a correlação de erro e a chave de idempotência do evento. | Renomear ou documentar. |
| A2-7 | m | Limites numéricos sem o rótulo de proposta. | Rotular. |
| A2-8 | m | Regra de 403 e 404 indefinida em alguns casos. | Tabela única com o A6. |

### A4, casos geoespaciais e prioridade

Todos os números refeitos pelo revisor conferem.

| ID | Sev. | Defeito | Correção sugerida |
| --- | --- | --- | --- |
| A4-1 | I | Duas caixas da mesma foto, perto de uma ocorrência existente, seriam unidas a ela. | No máximo uma detecção por foto por ocorrência; a segunda vai a revisão. |
| A4-2 | m | A incerteza do caso A-08 pressupõe distância não declarada. | Declarar. |
| A4-3 | m | Valor de controle da distância geodésica sem fonte. | Citar a fonte. |
| A4-4 | m | Ações usadas na tabela de reparo não existem no contrato. | Incluir na lista de campos pedidos ao A2. |
| A4-5 | m | Regra de incerteza muda de soma quadrática para linear sem explicação. | Rotular como proposta e justificar. |

### A5, wireframes e mocks

| ID | Sev. | Defeito | Correção sugerida |
| --- | --- | --- | --- |
| A5-1 | I | Os mocks não validam contra o YAML do A2. | Regenerar depois das decisões do integrador. |
| A5-2 | m | A prioridade do mock é incoerente com os próprios dados da ficha. | Recalcular pela regra aprovada. |
| A5-3 | m | Mensagem de "privacidade não concluída" exige um código que o contrato não tem. | Pedir o código ou retirar o texto. |
| A5-4 | m | Norma de acessibilidade citada sem fonte nem data. | Citar. |
| A5-5 | m | Mesma confusão de `request_id` do A2-6. | Separar os valores. |
| A5-6 | m | "E-mail e senha" é suposição. | Marcar "a decidir". |

### A6, matriz de ameaças e plano de CI

| ID | Sev. | Defeito | Correção sugerida |
| --- | --- | --- | --- |
| A6-1 | I | O prefixo `ISO-` dos testes colide com o catálogo do A2. | Catálogo único, com um dono. |
| A6-2 | I | Mesmo problema do A2-5 no CSV. | Regra por tipo de coluna. |
| A6-3 | m | Itens marcados como lacuna já têm proposta do A2. | Referenciar e avaliar a proposta. |
| A6-4 | m | Controles marcados "previsto" dependem de rotas que não existem. | Rebaixar para "parcial". |
| A6-5 | m | Ferramentas de CI citadas de memória. | Conferir no T01. |

### Integrador

Dez defeitos, todos corrigidos antes da publicação: redação do ADR, fonte da afirmação sobre os países do RDD2022, pergunta jurídica sobre a Ultralytics, responsável pelo Gate 0, critério de arquivamento marcado como proposta, conclusão sobre Dallas suavizada, fórmulas acrescentadas marcadas como proposta, entradas sem uso nas fórmulas, afirmação sem fonte e rótulo da tabela de receita. O checkpoint ausente foi criado.

## 3. Divergências entre agentes

Cada linha exige uma decisão do integrador, registrada em ADR, antes do congelamento do contrato.

| # | Tema | Situação |
| --- | --- | --- |
| D-01 | Códigos de classe | A2 usa `pothole` e `debris`; A3 usa `buraco` e `descarte_irregular`; A5 usa `buraco` e `entulho`. |
| D-02 | Idioma dos códigos | Estados e erros em inglês; ações, flags e motivos em português. |
| D-03 | Origem do ponto | Três nomes e três listas de valores, em A2, A4 e A5. |
| D-04 | Fator de prioridade desconhecido | A4 e A5 usam 0,5 como proposta; a forma de sinalizar difere. |
| D-05 | Reincidência e idade | Regra proposta pelo A4; mock do A5 não a segue. |
| D-06 | Ações que faltam | Rejeitar, iniciar atendimento e pedir retorno aparecem em A4 e A5 e não no contrato. |
| D-07 | Passagem sem detecção | A verificação de reparo depende de foto sem detecção, e a observação exige detecção. |
| D-08 | Pendência de revisão | A4 precisa gravá-la; não há lugar no schema. |
| D-09 | Instantes de reparo | Coluna própria (A4) ou derivar do evento (A2). |
| D-10 | Foto sem anonimização aprovada | 404 genérico (A2), mensagem própria (A5), indefinido (A6). |
| D-11 | Cobertura e contadores de descarte | Três formatos e três vocabulários. |
| D-12 | Metadados de captura | A1 e A4 pedem campos que o contrato recusa. |
| D-13 | 401 do dispositivo | Falta distinguir expirado de revogado. |
| D-14 | 403 e 404 dentro do mesmo município | Indefinido. |
| D-15 | Catálogo de testes de isolamento | Dois catálogos com o mesmo prefixo. |
| D-16 | Aplicação do RLS | Proposta do A2 com defeito; lacuna crítica na matriz do A6. |
| D-17 | CSV | Listas de caracteres diferentes; coordenada negativa não tratada. |
| D-18 | Rotas além das 15 | Sessão, secretarias, emissão de código e revogação. |
| D-19 | Tolerância de fronteira | Dentro do gate (A1) ou só no teste (A4). |
| D-20 | Idade do fix e raio de associação | Fix de até 2 s equivale a até 16,4 m de defasagem a 8,2 m/s, contra raio de 8 m. |
| D-21 | Evidência de reparo enviada por pessoa | A interface precisa; o contrato só aceita foto de dispositivo. |

## 4. Valores reconferidos pelo revisor

Calculados de forma independente, com Python e biblioteca padrão.

| Item | Valor do documento | Valor obtido |
| --- | --- | --- |
| A1, 19 m N, 20 m L, 21 m N | 19,0032; 19,9993; 21,0048 m | Iguais |
| A4, fronteiras do raio | 7,901 e 8,101 m | Iguais |
| A4, distância geodésica de controle | 54.972,271 m | Igual |
| A4, prioridades S-04, S-11, S-12 | 83; 33; 69 | Iguais |
| A5, prioridade do mock | 57 | 57 com os fatores do mock; 60 pela regra do A4 |
| Custo, km, fotos e GB por mês | 8.800; 440.000; 176 | Iguais |
| Custo, teto mensal da dispensa | R$ 5.457,68 | Igual |
| YAML do A2 | Válido, 15 rotas | Válido, 15 rotas, nenhuma faltando ou sobrando |

O integrador refez à parte as distâncias do A1 e do A4 por Haversine e a validação do YAML, com o mesmo resultado.

## 5. Achados de maior consequência

1. **Raio de associação contra precisão de localização (A4).** Num modelo ilustrativo, com erro mediano de 5 m, duas estimativas independentes do mesmo buraco ficam a até 8 m em cerca de 59% dos casos. O raio de 8 m do R1 pode gerar muitas duplicatas. É aritmética, não medição.
2. **Amostragem a 5 e 10 m (A1).** Se o GPS entregar um fix por segundo, o gate por distância só alcança 5 m até 18 km/h e 10 m até 36 km/h. A comparação 5, 10 e 20 m dependeria de captura densa reamostrada.
3. **Licenças (A3).** A Ultralytics declara que modelos treinados com seu YOLO ficam sob AGPL-3.0 por padrão. Os dois modelos do Hugging Face podem ficar inelegíveis até para bancada interna. A licença CC BY 4.0 do RDD2022 no Figshare não foi confirmada.
4. **Material publicado é insuficiente para regressão numérica (A3).** Nenhum dos dois repositórios publica anotações individuais nem imagens de validação, então o manifesto por amostra do R1.1 §3.2 não é cumprível.
5. **Isolamento por município (A2 e A6).** A forma de aplicar o RLS precisa de ADR antes do T01.
6. **Quarentena de 24 h (A6).** Não está definido o que acontece com o original se a anonimização falhar ou atrasar.
