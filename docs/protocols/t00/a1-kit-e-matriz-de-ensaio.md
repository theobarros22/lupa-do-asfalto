# Lupa do Asfalto — A1: kit por veículo e matriz de ensaio de captura

- **Tarefa:** T00 (preparação de T02)
- **Agente:** A1 — Android/Campo
- **Status:** PROPOSTA, não congelada (Gate 0 pendente)
- **Data:** 2026-12-22
- **Commit base:** bad80f6
- **Revisão:** 2026-12-22, corrigida pela [revisão cruzada](../../reports/t00/revisao-cruzada-t00.md) (A1-1 a A1-6) e pelo [ADR-0002](../../adr/ADR-0002-decisoes-de-contrato-para-t01.md), que prevalece sobre este documento; segunda correção no mesmo dia, pela seção 7 do ADR (E-05, E-09, E-10, E-11)

Especificação para revisão do integrador. Nenhum código de produto, aparelho, ensaio de rua ou medição existe nesta data. Todo número abaixo vem do R1/R1.1 (citado), de fonte citada, ou está rotulado **proposta** ou **a medir**. Referências: [R1](../../superpowers/plans/lupa-do-asfalto-r1.md), [R1.1](../../superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md), [handoff](../../superpowers/plans/lupa-do-asfalto-handoff-r1.md).

## 1. Kit por veículo

Critérios de seleção, sem marca. R1 §4 exige aparelho e suporte fixos, calibração registrada, carregador e aviso visível; T08 exige kit aprovado pelo operador e manual de uma página do motorista.

### 1.1 Aparelho Android

| Critério | Requisito mínimo | Origem |
|---|---|---|
| Versão do sistema | Android 14 (API 34) ou superior, para ensaiar as regras de serviço em primeiro plano que o R1 cita | R1 §4; proposta |
| Câmera traseira | Saída JPEG de pelo menos 1920×1080 (**proposta**; no R1 a resolução só aparece em exemplo sintético); arquivo dentro dos limites iniciais da API (5 MiB, 12 MP; R1 §3) | proposta; R1 §3 |
| Foco e exposição | Foco fixável no infinito e exposição utilizável com veículo em movimento; nitidez **a medir** na bancada | proposta |
| GNSS | Fornece precisão horizontal, velocidade, rumo e instante do fix; taxa de fix **a medir** (ver §4.4) | R1 §4 |
| Armazenamento livre | Teto de spool de 8 GB (R1 §4, "a confirmar no aparelho") mais margem **a medir** | R1 §4 |
| Térmica | Sustenta um turno no suporte, sob sol e carregando, sem desligar a câmera; **a medir** | R1 §4, T02 |
| Bateria | Não é fonte primária; deve tolerar carga contínua. Limite de carga configurável é desejável | proposta |
| Conectividade | Wi-Fi para sincronização na garagem; chip de dados é opcional (pergunta P5) | R1 R2 |
| Atualizações | Suporte de segurança vigente durante o piloto; conferir na cotação | proposta |
| Modelo e preço | **a cotar** | — |

Usar um único modelo de aparelho no piloto reduz o número de perfis de câmera a calibrar (proposta).

### 1.2 Suporte, energia, aviso e calibração

| Item | Critério | Campo a registrar |
|---|---|---|
| Suporte | Fixação rígida, posição repetível depois de retirar e recolocar o aparelho, lente desobstruída, sem bloquear a visão do motorista nem airbag. Vibração **a medir** | tipo, ponto de fixação, foto do kit instalado (sem pessoas) |
| Energia | Alimentação veicular contínua. Levantar a tensão do veículo (12 V ou 24 V) e se a tomada desliga com a ignição, antes de cotar. Cabo preso | tensão, tipo de tomada, corrente do carregador; preço **a cotar** |
| Aviso de captura | Aviso visível no veículo de que há captura de imagens da via. Texto e canal do titular dependem do controlador e do jurídico (R1 §5) | texto aprovado, posição; arte **a cotar** |
| Calibração | Por kit, em área segura, com alvos em distâncias conhecidas (R1 §4). Refazer se o suporte ou o aparelho mudar | campos de `camera_profiles`: orientação, FOV/intrínsecos, altura, inclinação, resolução, hash do relatório |
| Operação | Iniciar e encerrar turno com uma ação, veículo parado; nenhuma interação ao dirigir (R1 R1, T02) | manual de uma página (T08) |

Não captar áudio (R1 §4). Um `camera_profile` novo é criado sempre que mudar aparelho, suporte, altura ou inclinação.

## 2. Requisitos de plataforma Android

Consulta em 2026-12-22 pela ferramenta de leitura de páginas; as respostas vieram de cópias armazenadas com data de coleta entre 2026-12-19 e 2026-12-22. Status possíveis: **verificado na fonte** ou **não verificado nesta sessão**.

Fontes:

- [F1] https://developer.android.com/develop/background-work/services/fgs/service-types
- [F2] https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start
- [F3] https://developer.android.com/develop/background-work/services/fgs/declare
- [F4] https://developer.android.com/about/versions/15/behavior-changes-15
- [F5] https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work
- [F6] https://developer.android.com/develop/background-work/background-tasks/persistent/how-to/manage-work
- [F7] https://developer.android.com/media/camera/camerax/architecture

| # | Afirmação | Fonte | Status |
|---|---|---|---|
| A1 | A partir do Android 14 (API 34), todo serviço em primeiro plano declara um tipo adequado | F1 | verificado na fonte |
| A2 | Tipo `camera`: declarar a permissão `FOREGROUND_SERVICE_CAMERA`, passar `FOREGROUND_SERVICE_TYPE_CAMERA` a `startForeground()` e ter a permissão de execução `CAMERA` concedida | F1 | verificado na fonte |
| A3 | Tipo `location`: declarar `FOREGROUND_SERVICE_LOCATION`, passar `FOREGROUND_SERVICE_TYPE_LOCATION`, ter serviços de localização ligados e ao menos `ACCESS_COARSE_LOCATION` ou `ACCESS_FINE_LOCATION` | F1 | verificado na fonte |
| A4 | Vários tipos no mesmo serviço são declarados com `\|` em `android:foregroundServiceType` (para nós, `camera\|location`) | F3 | verificado na fonte (o exemplo da página é `camera\|microphone`) |
| A5 | Tipo ausente no manifesto gera `MissingForegroundServiceTypeException` em `startForeground()` | F3 | verificado na fonte |
| A6 | No Android 14+, o sistema confere as permissões do tipo ao criar o serviço e lança `SecurityException` se faltarem | F2 | verificado na fonte |
| A7 | Apps com alvo Android 12 (API 31)+ não iniciam serviço em primeiro plano em segundo plano, salvo exceções; a falha é `ForegroundServiceStartNotAllowedException` | F2 | verificado na fonte |
| A8 | Câmera e localização são permissões "durante o uso": o serviço não pode ser criado com o app em segundo plano, mesmo dentro das exceções de A7. É preciso chamar `startForegroundService()` com uma activity visível | F1, F2 | verificado na fonte |
| A9 | Serviço `location` só pode ser criado em segundo plano com `ACCESS_BACKGROUND_LOCATION` | F1 | verificado na fonte |
| A10 | Receptor de `BOOT_COMPLETED` não pode lançar serviço `camera` (alvo Android 15, API 35); gera `ForegroundServiceStartNotAllowedException` | F4, F1 | verificado na fonte |
| A11 | `PermissionChecker.checkSelfPermission` não detecta a situação de A8: retorna concedido em segundo plano | F2 | verificado na fonte |
| A12 | WorkManager: `NetworkType.UNMETERED` restringe o trabalho a rede não tarifada (a página dá Wi-Fi como exemplo) | F5 | verificado na fonte |
| A13 | Se a restrição deixa de valer durante a execução, o WorkManager para o worker e tenta de novo quando ela voltar a valer | F5 | verificado na fonte |
| A14 | `Result.retry()` reagenda conforme política de backoff; padrão `EXPONENTIAL` com 30 s; atraso mínimo de 10 s | F5 | verificado na fonte |
| A15 | Trabalho único: `enqueueUniqueWork(nome, política, pedido)`; `KEEP` mantém o existente e ignora o novo | F6 | verificado na fonte |
| A16 | CameraX liga casos de uso a um ciclo de vida com `bindToLifecycle()`; há caso de uso de captura de imagem; um `LifecycleOwner` próprio é permitido | F7 | verificado na fonte |
| A17 | CameraX exige a permissão `CAMERA`; a página informa Android 7.0 (API 24) como mínimo | F7 | verificado na fonte (conferir de novo ao fixar a versão da biblioteca) |
| A18 | Uso de CameraX dentro de um `Service` (por exemplo com `LifecycleService`) | F7 | não verificado nesta sessão (a página não menciona Service) |
| A19 | Trabalho do WorkManager persiste após reboot e reinício do app | F5, F6 | não verificado nesta sessão (as páginas lidas não afirmam) |
| A20 | Permissão `POST_NOTIFICATIONS` no Android 13+ para a notificação persistente | — | não verificado nesta sessão |
| A21 | Leitura de estado térmico, espaço livre e efeito de economia de bateria de fabricantes sobre o serviço | — | não verificado nesta sessão |

Consequências para o desenho (decorrem de A7–A10 e confirmam o R1 §4):

1. O turno só começa por toque do motorista com a tela do app visível. Não há início automático após reboot, morte do processo ou revogação de permissão: o app mostra "turno interrompido" e pede retomada explícita.
2. Não pedir `ACCESS_BACKGROUND_LOCATION` (proposta): a captura depende da câmera, que não tem equivalente; a permissão extra aumentaria a exposição de privacidade sem ganho.
3. A sincronização é separada da captura: trabalho único por dispositivo, `UNMETERED`, política `KEEP`, backoff exponencial (A12–A15). Funciona sem turno ativo.
4. A checagem de permissões antes de iniciar o turno é feita na activity visível, não dentro do serviço (A11).

## 3. Especificação do `DistanceGate`

Módulo Kotlin puro, sem dependência do Android (R1 T02): `DistanceGate(receivedFix, lastCapture, config) -> Decisão`.

### 3.1 Entradas e configuração

- `receivedFix`: ausente, ou latitude, longitude, precisão horizontal (m), velocidade (m/s), instante monotônico do fix. O heading não entra no gate: segue como metadado da foto (§7.1) e sua ausência não invalida o fix.
- `lastCapture`: posição do fix da última captura **válida** do turno, ou ausente.
- `agora`: instante monotônico da avaliação, injetado (permite teste determinístico).
- `config` (valores iniciais do R1 §4): distância mínima 20 m, velocidade mínima 5 km/h, definida no código como `5.0 / 3.6` m/s em `Double`, sem constante arredondada, precisão máxima 15 m, idade máxima do fix 2 s. Não há tolerância de distância (ADR-0002 D-19). Proposta: raio terrestre R = 6 371 008,8 m.

### 3.2 Regra de decisão

Avaliar na ordem; a primeira condição atendida encerra. São três decisões: `capturar`, `descartar` (incrementa o contador do motivo, R1 §4) e `aguardar` (distância ainda não percorrida: não é descarte e não é contada, ADR-0002 D-11). A distância é avaliada antes da velocidade para que veículo parado perto da última foto não gere descartes.

| Ordem | Condição | Decisão | Motivo |
|---|---|---|---|
| 0 | `receivedFix` ausente | descartar | `sem_fix` |
| 1 | Latitude/longitude fora de faixa, valor não finito, ou precisão/velocidade ausente ou negativa | descartar | `fix_invalido` |
| 2 | `agora − instante_do_fix` > 2 s (ou negativo) | descartar | `fix_velho` |
| 3 | precisão > 15 m | descartar | `precisao_baixa` |
| 4 | há `lastCapture` e Haversine(`lastCapture`, `receivedFix`) < 20 m | aguardar | — (não contado) |
| 5 | velocidade < 5 km/h | descartar | `velocidade_baixa` |
| 6 | não há `lastCapture` | capturar | `primeira_do_turno` |
| 7 | caso contrário (distância ≥ 20 m) | capturar | `distancia_ok` |

`primeira_do_turno` e `distancia_ok` são rótulos locais de captura, não motivos de descarte. A lista de `discard_counts` é fechada, com oito motivos (ADR-0002 D-11 e E-09):

| Motivo | Onde é contado |
|---|---|
| `sem_fix`, `fix_invalido`, `precisao_baixa`, `velocidade_baixa` | no gate, regra acima |
| `fix_velho` | no gate, ou na exposição da imagem quando `fix_age_ms` > 2000 |
| `qualidade_imagem` | depois da captura, antes de entrar na fila; critério e limiar **a medir** na bancada |
| `sem_espaco` | falha de escrita ou teto de spool atingido |
| `camera_indisponivel` | câmera ocupada, interrompida ou com erro no disparo |

**Unidade de contagem (E-09).** Os contadores somam avaliações do gate, no máximo uma por segundo, não eventos de GPS. Cada avaliação soma no máximo um motivo, inclusive quando decide `capturar` e a foto é descartada depois.

**Quando avaliar (proposta).** Um relógio monotônico de 1 s dispara a verificação. Se há fix ainda não avaliado, usa o mais recente. Se não há e o último tem até 2 s, não avalia. Se não há e o último passou de 2 s, ou nunca houve fix no turno, avalia com `receivedFix` ausente e conta `sem_fix`. Assim, `fix_velho` fica para o fix que chega atrasado ou envelhece até a exposição, e `sem_fix`, para a perda de sinal.

**Idade na exposição (E-10).** `fix_age_ms` é o instante monotônico da exposição menos o do fix. Acima de 2000 ms, a foto não entra na fila, o arquivo temporário é apagado e conta `fix_velho`. Com exatamente 2000 ms, é aceita.

Limites inclusivos a favor da captura: idade = 2,000 s, precisão = 15,0 m, velocidade = 5 km/h e distância = 20 m passam. A idade usa relógio monotônico, nunca o relógio de parede (um relógio errado não deve afetar o gate). `lastCapture` só é atualizado quando o JPEG e o registro da fila foram persistidos; uma captura que falha ou é descartada depois do disparo (qualidade ou idade do fix) não move a referência.

### 3.3 Pares de coordenadas sintéticas

Calculados por script de rascunho (`/home/claude/scratch/a1/gate_cases_r2.py`, fora do repositório), executado em 2026-12-22. Origem: (−23.5505000, −46.6333000), o ponto sintético do exemplo do R1 §3. Destino arredondado a 7 casas decimais (passo de 1e-7 grau em latitude = 11,12 mm). N = deslocamento para o norte, L = para o leste.

| Alvo (m) | Direção | lat2 | lon2 | Haversine (m) | Erro (mm) | Gate (≥ 20 m) |
|---:|---|---:|---:|---:|---:|---|
| 0 | N | −23.5505000 | −46.6333000 | 0,0000 | 0,0 | aguardar |
| 19 | N | −23.5503291 | −46.6333000 | 19,0032 | +3,2 | aguardar |
| 19 | L | −23.5505000 | −46.6331136 | 19,0004 | +0,4 | aguardar |
| 19,8 | N | −23.5503219 | −46.6333000 | 19,8038 | +3,8 | aguardar |
| 19,8 | L | −23.5505000 | −46.6331058 | 19,7955 | −4,5 | aguardar |
| 20,2 | N | −23.5503183 | −46.6333000 | 20,2041 | +4,1 | capturar |
| 20,2 | L | −23.5505000 | −46.6331018 | 20,2032 | +3,2 | capturar |
| 21 | N | −23.5503111 | −46.6333000 | 21,0048 | +4,8 | capturar |
| 21 | L | −23.5505000 | −46.6330940 | 20,9983 | −1,7 | capturar |
| 30 | N | −23.5502302 | −46.6333000 | 30,0004 | +0,4 | capturar |

**Sem tolerância no gate** (ADR-0002 D-19). Os pares de alvo 20 m foram retirados: o arredondamento da coordenada os deixava a milímetros do limiar (20,0040 m ao norte e 19,9993 m a leste). Os pares de 19,8 e 20,2 m ficam a pelo menos 0,19 m da fronteira por Haversine. Num cálculo elipsoidal local aproximado (WGS84), dão 19,7249 e 19,8282 m, e 20,1236 e 20,2366 m, ou seja, a mesma decisão. A tolerância existe só na asserção dos testes sobre a distância calculada (proposta: ± 0,001 m). A diferença para a distância que o Android calcula está **a medir**; o módulo usa só o Haversine com R fixo para ser reprodutível.

### 3.4 Casos de teste

Salvo indicação, o fix tem precisão 6,2 m, velocidade 8,2 m/s (valores do exemplo do R1 §3) e idade 0,5 s (proposta).

| ID | Última captura | Fix recebido | Variação | Esperado |
|---|---|---|---|---|
| DG01 | ausente | origem | — | capturar, `primeira_do_turno` |
| DG02 | origem | origem (0 m) | — | aguardar, nenhum contador muda |
| DG03 | origem | 19 m N (19,0032 m) | — | aguardar |
| DG04 | origem | 19 m L (19,0004 m) | — | aguardar |
| DG05 | origem | 20,2 m N (20,2041 m) | — | capturar, `distancia_ok` |
| DG06 | origem | 20,2 m L (20,2032 m) | — | capturar, `distancia_ok` |
| DG07 | origem | 21 m N (21,0048 m) | — | capturar, `distancia_ok` |
| DG08 | origem | 21 m N | idade 2,001 s | descartar, `fix_velho` |
| DG09 | origem | 21 m N | idade 2,000 s | capturar |
| DG10 | origem | 21 m N | precisão 15,1 m | descartar, `precisao_baixa` |
| DG11 | origem | 21 m N | precisão 15,0 m | capturar |
| DG12 | origem | 21 m N | velocidade 1,38 m/s (4,97 km/h) | descartar, `velocidade_baixa` |
| DG13 | origem | 21 m N | velocidade 1,39 m/s (5,004 km/h) | capturar |
| DG14 | origem | 21 m N | idade 3 s e precisão 30 m | descartar, `fix_velho` (ordem da regra) |
| DG15 | origem | 21 m N | precisão não finita | descartar, `fix_invalido` |
| DG16 | origem; captura em 21 m N falhou ao persistir | 30 m N | — | capturar, `distancia_ok`: 30,0004 m desde a origem. Se a referência tivesse avançado para o fix que falhou, seriam 8,9957 m e o resultado seria aguardar |
| DG17 | origem; captura em 21 m N persistida | 30 m N | — | aguardar: 8,9957 m desde a última foto (controle do DG16) |
| DG18 | origem | 19,8 m N (19,8038 m) e 19,8 m L (19,7955 m) | — | aguardar nos dois |
| DG19 | origem | 21 m N | velocidade exatamente `5.0 / 3.6` m/s, em `Double` | capturar (limiar inclusivo) |
| DG20 | — | distância injetada no comparador, sem coordenadas | 20,0 m; maior `Double` abaixo de 20,0 | capturar; aguardar |
| DG21 | origem | 19 m N | velocidade 0 | aguardar, `velocidade_baixa` não incrementa |
| DG22 | origem | 21 m N | idade 1,900 s no gate; exposição 0,200 s depois | gate decide capturar; `fix_age_ms` = 2100; foto descartada, `fix_velho` +1, `lastCapture` continua na origem |
| DG23 | origem | 21 m N | idade 1,900 s no gate; exposição 0,100 s depois | `fix_age_ms` = 2000; foto aceita |
| DG24 | origem | ausente por 5 avaliações seguidas, uma por segundo | — | descartar nas cinco, `sem_fix` = 5 |
| DG25 | origem | 5 fixes no mesmo segundo, todos com precisão 30 m | — | uma avaliação, `precisao_baixa` = 1 |

DG16, DG17 e DG22 a DG25 exercitam o gate junto com quem o chama e atualiza `lastCapture`, com relógio injetado. No DG19, o teste usa a mesma constante da configuração: 5/3,6 convertido para `Float` e de volta dá 1,38888884 m/s, abaixo do limiar em `Double`.

## 4. Matriz de ensaio de T02

"Físico" = exige aparelho físico. Os demais rodam em teste local (JVM) ou instrumentado com servidor simulado, sempre com JPEG sintético gerado pelo teste. Nenhum ensaio usa imagem de rua antes do gate e da autorização do controlador.

| ID | Cenário | Pré-condição | Passos | Resultado esperado | Evidência | Físico |
|---|---|---|---|---|---|---|
| E01 | Sem rede durante o turno | Turno ativo, rede desligada | Capturar N itens; religar Wi-Fi | Captura não para; fila cresce; após Wi-Fi todos chegam a `acked`, sem duplicata | Contagem da fila antes/depois; registros do servidor simulado | Sim |
| E02 | Rede tarifada apenas | Wi-Fi desligado, dados móveis ligados | Capturar; aguardar | Nenhum envio em rede tarifada; itens seguem `pending` | Registro do worker; contagem de requisições = 0 | Sim |
| E03 | Reboot com turno ativo | Turno ativo com itens em fila | Reiniciar o aparelho; abrir o app | Captura não reinicia sozinha; app mostra turno interrompido e pede retomada; fila íntegra; sincronização retoma | Tela de estado; contagem de itens e hashes antes/depois | Sim |
| E04 | Processo morto entre gravar arquivo e registrar fila | Ponto de falha injetado após o `rename` e antes da transação | Matar o processo; reabrir | Recuperação encontra o arquivo órfão e o registra ou descarta por regra explícita e contada; nenhum registro sem arquivo | Teste automatizado; contador de órfãos | Não |
| E05 | Processo morto durante `uploading` | Item em `uploading` | Matar o processo; reabrir | Item volta a `pending` com o mesmo `photo_id` e é reenviado | Teste automatizado; `photo_id` igual nas duas requisições | Não |
| E06 | Espaço baixo no aparelho | Armazenamento quase cheio | Capturar até falhar a escrita | Captura pausa com alerta; nenhum arquivo parcial entra na fila; nada em fila é apagado | Estado na tela; listagem do spool; contador `sem_espaco` | Sim |
| E07 | Teto de spool | Teto configurado em valor baixo para o ensaio | Capturar até o teto, sem rede | Captura pausa e alerta ao atingir o teto; retoma após ACKs liberarem espaço | Tamanho do spool; instantes de pausa e retomada; contador `sem_espaco` | Não |
| E08 | Câmera interrompida | Turno ativo | Abrir outro app de câmera ou receber chamada | Erro registrado com motivo; sem JPEG corrompido; captura retoma ou pede ação explícita | Contador `camera_indisponivel`; integridade dos JPEG | Sim |
| E09 | Permissão de câmera revogada | Turno ativo | Revogar nas configurações | Turno encerra de forma limpa; estado visível; fila preservada; retomada só com nova concessão e toque | Tela de estado; contagem da fila | Sim |
| E10 | Permissão de localização revogada ou GPS desligado | Turno ativo | Revogar ou desligar a localização | Sem captura sem fix válido; fix recebido e recusado conta pelo motivo; ausência de fix conta `sem_fix`, no máximo um por segundo; fila preservada | Contadores por motivo; estado na tela | Sim |
| E11 | Bloqueio de tela | Turno ativo | Bloquear a tela por período **a definir** | Captura continua com notificação persistente; taxa de captura comparável à de tela ligada | Série temporal de capturas | Sim |
| E12 | Superaquecimento | Aparelho no suporte, carregando, ambiente quente | Turno longo | Alerta ao operador; pausa controlada se o sistema limitar a câmera; sem perda da fila | Temperatura e estado térmico no tempo; contador de pausas | Sim |
| E13 | Relógio de parede errado | Relógio adiantado/atrasado manualmente | Capturar e enviar | Gate não é afetado (relógio monotônico); `captured_at` e `gps_at` enviados como lidos; `fix_age_ms` correto, por vir do relógio monotônico; servidor aplica sua tolerância; rejeição não apaga o item | Metadados enviados; resposta do servidor | Sim |
| E14 | Token expirado (401 `token_expired`) | Servidor simulado responde 401 `token_expired`; renovação disponível | Enviar | App renova em `/v1/device/token` e reenvia com o mesmo `photo_id`; não pede novo cadastro; nenhum JPEG apagado. Se a renovação falhar por rede ou 503, item segue `pending` com backoff | Ordem das requisições; contagem da fila | Não |
| E21 | Dispositivo revogado (401 `device_revoked`) | Servidor simulado responde com esse código no envio ou na renovação | Com turno ativo, enviar; depois avançar o relógio injetado além do prazo do spool | Captura e envio param, sem tentar renovar em laço; app mostra o bloqueio e pede novo cadastro; fotos retidas ficam até o prazo do spool e então são apagadas, com contagem local registrada. Prazo proposto: 7 dias, a confirmar (ADR-0002 E-05) | Capturas depois do 401 = 0; contagem da fila antes e depois do prazo; estado na tela | Não |
| E22 | Credencial inválida (401 `credential_invalid`) | Servidor simulado responde com esse código no envio ou na renovação | Enviar | Envio para, sem tentar renovar em laço; itens ficam `pending`; app pede novo cadastro; nenhum JPEG apagado por causa do erro | Contagem da fila; estado na tela | Não |
| E15 | 503 | Servidor simulado responde 503 | Enviar | Nova tentativa com backoff; mesmo `photo_id` | Instantes das tentativas | Não |
| E16 | Timeout depois da gravação remota | Servidor grava e não responde | Enviar; reenviar | Reenvio recebe 200 duplicado; item vira `acked`; uma só foto no servidor | Registros do servidor simulado | Não |
| E17 | 200 duplicado | Item já existe no servidor | Reenviar | Tratado como ACK; arquivo local liberado só depois | Estado do item | Não |
| E18 | 409 conflito | Mesmo `photo_id`, digest diferente | Enviar | Item vai a estado terminal local visível, sem repetição infinita e sem apagar o JPEG em silêncio (ver P3) | Estado do item; contador | Não |
| E19 | Encerrar turno com fila pendente | Itens `pending` | Encerrar; religar rede | `close` leva `discard_counts` só com os oito motivos da §3.2; `close` pode chegar antes das fotos; uploads do turno continuam aceitos (R1 §3) | Ordem das requisições; corpo do `close` | Não |
| E20 | Bateria, temperatura e volume | Kit montado | Turno de duração **a definir** | Sem critério de aceite ainda: só medição | Bateria (%), temperatura, bytes/foto, fotos/km | Sim |
| E23 | Imagem recusada por qualidade | Avaliador de qualidade substituído por um que recusa | Capturar | Item não entra na fila; `qualidade_imagem` incrementa; `lastCapture` não muda | Contador; estado da fila | Não |

No E21, o aparelho sem rede só descobre a revogação no contato seguinte com a API; até lá, a captura continua.

Contadores de órfãos (E04), pausas (E12), conflitos (E18) e exclusões por revogação (E21) são diagnóstico local do aparelho e não entram em `discard_counts`.

Critério geral (R1 §9): 0 perdas de itens confirmados e 0 duplicatas para os mesmos IDs. Em todo cenário, comparar a lista de `photo_id` e SHA-256 do aparelho com a do servidor simulado.

## 5. Bancada de amostragem e roteiro dos 10 km

**Metas propostas, não resultados.** Nada abaixo foi executado.

### 5.1 Limite aritmético a confirmar

O gate só decide capturar com fix novo e avalia no máximo uma vez por segundo (ADR-0002 E-09), então fix mais frequente não reduz o espaçamento. Se o fix chegar a 1 por segundo (hipótese, taxa real **a medir**), o espaçamento mínimo possível é velocidade × 1 s:

| Espaçamento | Velocidade máxima que ainda atinge o espaçamento com 1 fix/s |
|---:|---:|
| 5 m | 18 km/h |
| 10 m | 36 km/h |
| 20 m | 72 km/h |

É aritmética, não medição. Se a taxa real for essa, 5 m e 10 m não são atingíveis em velocidade normal de via só com o gate por GPS, e a comparação do R1.1 §4 depende da captura densa de referência reamostrada, não de três configurações do gate.

### 5.2 Bancada (sem rua)

| O que medir | Como | Unidade |
|---|---|---|
| Taxa real de fix e idade típica | Registrar instantes dos fixes com o aparelho parado e em trajeto autorizado | fix/s, s |
| Latência do disparo ao arquivo persistido | Instante do pedido de captura até o registro na fila | ms (P50/P95) |
| Cadência máxima sustentada | Trajeto de GPS simulado a 5, 10 e 20 m em velocidades de 10 a 60 km/h (proposta) | fotos/s sem descarte |
| Tamanho do JPEG | Média e P95 por resolução e qualidade | KB (R1 §10 assume 400 KB) |
| Diferença `captured_at` − `gps_at` e `fix_age_ms` | Por foto; a 8,2 m/s, um fix de 2 s equivale a 16,4 m de defasagem (ADR-0002 D-20) | ms |
| Temperatura e bateria | Ao longo do ensaio | °C, %/h |

### 5.3 Roteiro dos 10 km controlados

1. Pré-requisitos: Gate 0 ou autorização expressa de prova; rota aprovada pelo controlador; aviso de captura instalado; kit calibrado; fotos tratadas como dado protegido (R1 T02).
2. Rota de 10 km (R1 T02) com trechos de velocidade variada, paradas, e ao menos um trecho de céu obstruído (proposta). Motorista não opera o app em movimento; um segundo ocupante observa.
3. O app grava, além das fotos, o traço de todos os fixes recebidos e a decisão do gate para cada um.
4. Durante a rota: desligar a conexão em um trecho e religar ao final (aceite do R1 T02).
5. Depois: recalcular o gate fora do aparelho sobre o traço de fixes e comparar com o que foi persistido e enviado.

| Indicador | Definição proposta |
|---|---|
| Captura elegível | Fix para o qual a regra da §3.2 decide "capturar" |
| Taxa de captura | elegíveis com JPEG e registro persistidos ÷ elegíveis. **Meta proposta ≥ 95%** (R1 §9) |
| Taxa de entrega | elegíveis com ACK do servidor ÷ elegíveis. **Meta proposta ≥ 95%** (R1.1 §5) |
| Descarte por motivo | Contagem e proporção de cada um dos oito motivos da §3.2; `aguardar` não entra |
| Cobertura | Derivada dos pontos das fotos (ADR-0002 D-11), sem tabela de segmentos na v1: soma dos trechos com captura ÷ comprimento da rota; listar lacunas maiores que o dobro do espaçamento (proposta) |
| Correlação de tempo | Distribuição de `captured_at` − `gps_at`; itens acima de 2 s listados; distribuição de `fix_age_ms`, que em foto aceita não passa de 2000 |
| Precisão entre 8 e 15 m | Fotos aceitas nessa faixa ÷ fotos aceitas. Vão a revisão, sem associação automática; se a proporção for alta, o limite muda (ADR-0002 E-11) |
| Perdas e duplicatas | Diferença entre lista do aparelho e do servidor; **meta proposta: 0 e 0** |

O relatório mostra numerador e denominador de cada taxa. A taxa de captura não mede cobertura: um trecho inteiro sem fix válido não gera elegíveis e só aparece no indicador de cobertura e nos contadores de descarte.

## 6. Padrões do KartaView a reaproveitar

Leitura dos três arquivos citados no R1.1 §1, no commit `f7caec2d1bbeab1722348d3058addfa0b608699f` (MIT), em 2026-12-22. Só leitura; nenhum código copiado. O app deles usa Camera2 e Java; o nosso desenho segue Kotlin/CameraX/Room/WorkManager.

| Padrão observado | Arquivo | Como usar no nosso desenho |
|---|---|---|
| Cada frame tem identificador próprio (UUID) e índice sequencial dentro da sequência | `FramePersistenceManager.java` | `photo_id` (UUID gerado no aparelho) e `seq` por turno, já previstos no R1 §3 |
| A localização é persistida por frame, com o tamanho do arquivo e o instante | `FramePersistenceManager.java` | Uma linha Room por foto com fix, precisão, instantes e bytes |
| Falha em qualquer passo (linha, arquivo, localização) desfaz o frame | `FramePersistenceManager.java` | Mesmo princípio. Diferença deliberada: lá a linha é gravada antes do arquivo; o R1 §2 pede arquivo temporário → SHA-256 → `rename` → transação. Manter a ordem do R1, que deixa só órfãos de arquivo, detectáveis |
| Escrita em fila de execução única de persistência | `FramePersistenceManager.java` | Um único executor de persistência; a câmera não bloqueia esperando disco |
| A sequência guarda agregados: contagem de frames, distância, tamanho em disco, versão do app, identificador remoto e um estado de consistência | `SequenceEntity.java` | Entidade local de turno com contagem, bytes, distância, versão do app e estado; alimenta a tela única (fila, espaço) sem varrer o disco |
| Caixa envolvente da sequência | `SequenceEntity.java` | Não adotar agora (YAGNI); a cobertura é calculada no servidor |
| Associação de posição a segmentos de via vindos do servidor, com janela de 2 s, histórico curto de posições e peso por rumo | `PositionMatcher.java` | Não levar para o aparelho. Serve só de referência: cobertura por segmento ficou fora da v1 (ADR-0002 D-11). O app envia o fix bruto, `fix_age_ms` e heading; o avanço da posição pela idade do fix (D-20) é feito fora do aparelho, antes da projeção |

O serviço de upload do KartaView é citado no R1.1, mas o arquivo não está entre as evidências listadas e não foi lido nesta sessão.

## 7. Contrato necessário do A2 e perguntas abertas

### 7.1 Campos de que o A1 precisa

| Objeto | Campo | Motivo |
|---|---|---|
| Dispositivo | `device_id`/`public_id` devolvido no cadastro; formato e validade do código de uso único | Tela de cadastro e armazenamento no Keystore |
| Dispositivo | Validade do token curto (**aberta**). Diferenciação do 401 **respondida** por D-13: `token_expired` renova; `device_revoked` e `credential_invalid` pedem novo cadastro; revogação vale na requisição seguinte e também para a captura (E-05) | E14, E21, E22 |
| Dispositivo | `camera_profile` atribuído e sua versão; configuração remota do gate (distância, velocidade, precisão, idade, teto de spool) ou ausência dela | Config do `DistanceGate` e auditoria |
| Turno | `shift_id` gerado no aparelho; `started_at`; `app_version` (**respondido**: vai no turno, D-12); `camera_profile` vigente | R1 §2 passo 1 |
| Turno | Corpo de `POST /v1/shifts/{id}/close`: `ended_at` e `discard_counts` com a lista fechada da §3.2 (**respondido** por D-11). Total de fotos: o ADR não prevê o campo (**aberta**) | R1 §4 e R1.1 §4 pedem contadores |
| Foto | `photo_id`, `shift_id`, `seq`, `captured_at`, `gps_at`, posição, `accuracy_m`, `speed_mps`, `heading_deg`, `camera_profile`, largura, altura, `sha256` | Já no exemplo do R1 §3 |
| Foto | `fix_age_ms`, opcional no contrato e sempre enviado pelo app, medido na exposição, no lugar do instante monotônico (**respondido** por D-12 e E-10). Fonte do fix, que o R1 §4 manda registrar: `heading_source` cobre só o heading (**aberta**) | Correção da posição por D-20 |
| Foto | `heading_deg` ausente vai nulo, nunca 0; `heading_accuracy_deg` e `heading_source` (`gnss`, `bussola`) opcionais (**respondido** por D-12). `speed_mps` sempre existe em foto capturada, porque o gate recusa fix sem velocidade | Sem heading válido, D-20 soma a defasagem à incerteza |
| Foto | Nome das partes do multipart, ordem, e onde vai o digest | Cliente de envio |
| Foto | Tolerância de relógio do servidor e código de erro para rejeição por horário | E13 |
| Foto | Quais respostas são terminais para o cliente (409, 413, 422) e quais repetem (429, 503, timeout); uso de `Retry-After` | E15–E18 |
| Foto | Corpo do 200 duplicado e do 202 (campos `duplicate`, `processing_state`) | Critério de ACK |

### 7.2 Perguntas ao integrador

O ADR-0002 respondeu **P4** e, em parte, **P6**. As demais (P1, P2, P3, P5, P7, P8, P9 e P10) seguem abertas.

- **P1. [ABERTA]** O Gate 0 autoriza compra ou empréstimo de um aparelho para a bancada da §5.2 (sem rua), ou isso também espera a aprovação comercial?
- **P2. [ABERTA]** Na primeira foto do turno (sem `lastCapture`), capturar assim que o fix for válido, como proposto em DG01?
- **P3. [ABERTA]** Item recusado de forma terminal (409, 413, 422): manter no aparelho até quando e quem autoriza a exclusão? O R1 proíbe apagar em silêncio item em fila e só define os estados `pending`/`uploading`/`acked`.
- **P4. [RESPONDIDA, D-19]** A tolerância ε = 0,05 m dentro do gate é aceitável, ou a tolerância deve existir só no teste? Resposta: só no teste; o gate é `distância >= 20 m`.
- **P5. [ABERTA]** Sincronização só em Wi-Fi (R1 R2) é definitiva para o piloto? Os veículos voltam a uma garagem com Wi-Fi? O R1 §4 manda testar "Wi-Fi/4G" sem dizer se 4G pode enviar.
- **P6. [PARCIAL, E-05]** Prazo máximo de permanência de uma foto no spool do aparelho (R1 §5 diz "prazo e limite operacionais definidos", sem valor). O ADR propõe 7 dias, a confirmar. Falta dizer desde quando o prazo corre e se, fora da revogação, item não enviado também é apagado ao vencer.
- **P7. [ABERTA]** Se a taxa de fix medida confirmar a §5.1, aceita-se que 5 m e 10 m sejam avaliados só por reamostragem da captura densa?
- **P8. [ABERTA]** Qual denominador vale para os 95%: capturas persistidas (R1 §9) ou persistidas e enviadas (R1.1 §5)? A §5.3 reporta os dois.
- **P9. [ABERTA]** Texto do aviso de captura e responsável por aprová-lo (controlador/jurídico).
- **P10. [ABERTA]** Tipo de veículo e tensão elétrica da frota-alvo, para fechar os critérios de energia e suporte.

### 7.3 Lacunas do ADR-0002 vistas pelo A1 — RESOLVIDAS

Respondidas na seção 7 do ADR-0002 e incorporadas acima.

| Lacuna | Resposta | Onde |
|---|---|---|
| Ausência de fix sem motivo | E-09: motivo `sem_fix` | §3.2, DG24, E10 |
| Unidade de contagem | E-09: avaliações do gate, no máximo uma por segundo | §3.2, DG25 |
| Instante de `fix_age_ms` | E-10: na exposição; acima de 2 s, descarte como `fix_velho` | §3.2, DG22, DG23 |
| Precisão de 15 m contra incerteza de 8 m | E-11: mantido de propósito; entre 8 e 15 m vai a revisão, proporção medida no T02 | §5.3 |

D-21 não muda a captura: a evidência de reparo na v1 vem de nova passagem do dispositivo, pelo mesmo gate e pela mesma fila. O app não terá envio de foto avulsa.
