# Lupa do Asfalto — casos geoespaciais, associação e regra de prioridade

- **Tarefa:** T00 (preparação de T05/T06)
- **Agente:** A4 — Geodados/Fluxo
- **Status:** PROPOSTA, não congelada (Gate 0 pendente). Nenhum código de produto foi criado.
- **Data:** 2026-12-22
- **Commit base:** bad80f6
- **Fontes:** R1 §2, §3, §4, T05, T06; R1.1 §4, §5; handoff (prompt do A4).

> **SINTÉTICO.** Todos os valores numéricos deste documento são sintéticos e calculados por script. Não há medição de campo, calibração real, PostGIS executado nem resultado de bancada. As metas do R1 aparecem como propostas, não como resultados.

## 0. Como os números foram obtidos

Script de rascunho, fora do repositório e não versionado: `/home/claude/scratch/a4/verifica_a4.py` (Python 3.13.18, só biblioteca padrão). Reproduzir: `python3 /home/claude/scratch/a4/verifica_a4.py`. SHA-256 do script `a194c9c4…2aba0`; da saída `29c2ed19…fc46d`. A saída completa segue na devolução ao integrador.

- **Distância:** inversa de Vincenty no elipsoide WGS84, implementada no script. Controle: linha Flinders Peak–Buninyong, valor publicado 54 972,271 m, obtido 54 972,271 m. É a geodésica do mesmo elipsoide que o `geography` do PostGIS usa por padrão; a igualdade com o `ST_Distance`/`ST_DWithin` reais **não foi verificada** (sem PostGIS neste ambiente) e fica para T05.
- **Haversine** (R = 6 371 008,8 m) foi calculada em paralelo. Na latitude dos exemplos, para 8 m: +0,400 % no eixo norte–sul, +0,118 % a 45°, −0,165 % no eixo leste–oeste. São até 3,2 cm em 8 m. Um teste de fronteira com margem menor que isso daria resultado diferente conforme a fórmula.
- **Coordenadas** arredondadas a 7 casas decimais (1,11 cm em latitude; 1,02 cm em longitude). Por isso as distâncias conferidas diferem do valor nominal em até cerca de 1 cm.
- **Ponto base sintético P0:** lat −23,5505000, lon −46,6333000 (o mesmo do exemplo de metadata do R1). Nele: 110 751,774 m por grau de latitude e 102 102,072 m por grau de longitude.

## 1. Método inicial de localização do objeto (R1 §4)

### 1.1 Entradas

| Origem | Campos |
|---|---|
| Captura (`photos`) | `capture_point` (lat, lon), `accuracy_m`, `heading_deg`, `speed_mps`, `captured_at`, `gps_at`, `width`, `height` |
| Detecção | `bbox` normalizada (x_min, y_min, x_max, y_max), y para baixo, origem no canto superior esquerdo |
| Calibração (`camera_profiles`) | altura `h`, inclinação para baixo `θ`, distância focal em pixels `f` (ou HFOV), ponto principal (cx, cy), faixa calibrada [d_min, d_max] e limite lateral |

### 1.2 Hipóteses

1. Piso plano e horizontal entre a câmera e o objeto, na altura da base do veículo.
2. Câmera pinhole calibrada, sem distorção residual, sem rolagem, eixo óptico alinhado ao eixo do veículo.
3. `heading_deg` é a direção do eixo do veículo, em graus a partir do norte verdadeiro, sentido horário, domínio [0, 360). Em curva isso é falso.
4. A posição GNSS é a posição da câmera no instante da foto (antena e câmera no mesmo aparelho).
5. O centro inferior da caixa toca o piso. Para buraco, esse ponto é a borda mais próxima da cavidade, não o centro: há viés de meio comprimento do objeto.

### 1.3 Fórmulas

Pixel de referência: `u = (x_min + x_max)/2 · W`, `v = y_max · H`. Normalizado: `x_n = (u − cx)/f`, `y_n = (v − cy)/f`, com `f = (W/2)/tan(HFOV/2)`.

Raio no referencial do veículo (frente F, direita R, baixo D), câmera inclinada θ para baixo:

```
raio = x_n·R + (cos θ − y_n·sen θ)·F + (sen θ + y_n·cos θ)·D
den  = sen θ + y_n·cos θ          # den ≤ 0: raio não toca o piso
k    = h / den
frente  = k·(cos θ − y_n·sen θ)   # equivale a h / tan(θ + atan(y_n))
direita = k·x_n
```

Deslocamento local para leste/norte, com ψ = heading em radianos:

```
E = frente·sen ψ + direita·cos ψ
N = frente·cos ψ − direita·sen ψ
```

Conversão para latitude/longitude (válida para dezenas de metros), com φ = latitude da câmera, a = 6 378 137 m, e² = f·(2 − f), f = 1/298,257223563:

```
M = a·(1 − e²) / (1 − e²·sen²φ)^1,5      N_v = a / (1 − e²·sen²φ)^0,5
lat = φ + (N / M)·180/π                  lon = λ + (E / (N_v·cos φ))·180/π
```

Em P0: M = 6 345 609,230 m; N_v = 6 381 547,990 m.

### 1.4 Incerteza (proposta a substituir pela bancada)

`uncertainty_m = raiz(accuracy_m² + σ_long² + σ_transv²)`, com `σ_long = h/sen²δ · σ_θ` (δ = atan(h/frente)) e `σ_transv = distância · σ_ψ`. Os valores de σ_θ e σ_ψ vêm da calibração; nos exemplos usei σ_θ = 1° e σ_ψ = 5° (SINTÉTICO). Não inclui erro do plano do piso nem do detector. A bancada (seção 6) deve substituir essa fórmula por erro medido por faixa de distância.

Sensibilidade com os parâmetros sintéticos da seção 2:

| Distância à frente | 1° de erro de inclinação | 5° de erro de heading | 1 px em v |
|---:|---:|---:|---:|
| 5 m | 0,34 m | 0,44 m | — |
| 10 m | 1,27 m | 0,87 m | 0,053 m |
| 15 m | 2,83 m | 1,31 m | — |
| 20 m | 5,01 m | 1,75 m | 0,209 m |
| 30 m | 11,24 m | 2,62 m | — |

O erro longitudinal cresce com o quadrado da distância. Isso justifica limitar o alcance.

### 1.5 Limites, flags e fallback

| Condição | Flag proposta | Saída |
|---|---|---|
| `den ≤ 0` (ponto na linha do horizonte ou acima) | `sem_intersecao_piso` | posição da câmera; incerteza desconhecida (nula) |
| `frente` fora de [d_min, d_max] ou `|direita|` acima do limite | `fora_alcance_calibrado` | posição da câmera; incerteza desconhecida |
| heading nulo, não finito ou fora de [0, 360) | `heading_invalido` | posição da câmera; incerteza = `accuracy_m` + distância no piso |
| `y_max` na borda inferior da imagem | `bbox_cortada_embaixo` | calcula, mas marca: a distância fica superestimada |
| perfil sem calibração registrada | `calibracao_ausente` | posição da câmera; incerteza desconhecida |
| `accuracy_m` acima do limite de qualidade | `gps_baixa_qualidade` | calcula; não permite associação automática (seção 3) |
| `|captured_at − gps_at|` acima do limite | `fix_defasado` | calcula; soma `speed_mps·Δt` à incerteza |
| entulho fora da pista (lateral) | `projecao_lateral_aproximada` | calcula; tratar como aproximação (R1 §4) |

No fallback, `method = "capture_point"`; no cálculo normal, `method = "ground_plane_v0"`. O GPS bruto da câmera fica sempre em `photos.capture_point`, separado da estimativa.

Defasagem captura/GPS: no exemplo do R1 (8,2 m/s, 123 ms) o veículo anda 1,009 m entre o fix e a foto. No limite do gate do R1 (fix de até 2 s) seriam 16,4 m a 8,2 m/s e 2,78 m a 5 km/h. Proposta: avançar a posição da câmera `speed_mps·Δt` ao longo do heading antes da projeção. Os exemplos abaixo usam Δt = 0.

### 1.6 O que o método NÃO sustenta

- Profundidade, área ou volume do buraco.
- Gravidade física. A gravidade da prioridade é classificação visual humana (R1 §4).
- Posição exata: a saída é estimativa com incerteza e não substitui visita da equipe.
- Objetos elevados, em rampa, lombada, guia ou calçada em nível diferente da pista.
- Qualquer alvo fora da faixa calibrada, ou captura em curva fechada.

## 2. Exemplos numéricos resolvidos (SINTÉTICO)

Perfil sintético: W×H = 1920×1080; HFOV = 70°; h = 1,40 m; θ = 10°; faixa calibrada 3–20 m à frente e ±6 m lateral; `accuracy_m` = 4,0. Derivados: f = 1371,022 px; VFOV = 42,996°; linha do horizonte em v = 298,25 px (y = 0,2762); borda inferior da imagem equivale a 2,285 m à frente. Câmera em P0.

| ID | bbox (x_min, y_min, x_max, y_max) | heading | (u; v) px | frente; direita (m) | E; N (m) | Saída lat; lon | Incerteza | Conferência Vincenty a partir de P0 |
|---|---|---:|---|---|---|---|---:|---|
| P-01 | 0,47; 0,415; 0,53; 0,455 | 0° | 960,00; 491,40 | 10,000; 0,000 | 0; 10 | −23,5504097; −46,6333000 | 4,29 m | 10,001 m, azimute 0,00° |
| P-02 | igual a P-01 | 90° | 960,00; 491,40 | 10,000; 0,000 | 10; 0 | −23,5505000; −46,6332021 | 4,29 m | 9,996 m, azimute 90,00° |
| P-03 | 0,6115; 0,415; 0,6715; 0,455 | 0° | 1231,68; 491,40 | 10,000; 2,000 | 2; 10 | −23,5504097; −46,6332804 | 4,29 m | 10,199 m, azimute 11,32° |
| P-04 | igual a P-03 | 90° | 1231,68; 491,40 | 10,000; 2,000 | 10; −2 | −23,5505181; −46,6332021 | 4,29 m | 10,195 m, azimute 101,34° |
| P-05 | 0,47; 0,2881; 0,53; 0,3281 | 0° | 960,00; 354,35 | 35,034; 0,000 | — | P0 (fallback) | nula | flag `fora_alcance_calibrado` |
| P-06 | 0,47; 0,20; 0,53; 0,25 | 0° | 960,00; 270,00 | sem interseção | — | P0 (fallback) | nula | flag `sem_intersecao_piso` (v < 298,25) |
| P-07 | igual a P-01 | nulo | 960,00; 491,40 | 10,000; 0,000 | — | P0 (fallback) | 14,00 m | flag `heading_invalido` |
| P-08 | igual a P-01 | NaN | idem | idem | — | P0 (fallback) | 14,00 m | flag `heading_invalido` |
| P-09 | igual a P-01 | 360,0 | idem | idem | — | P0 (fallback) | 14,00 m | flag `heading_invalido` |
| P-10 | igual a P-01 | −5,0 | idem | idem | — | P0 (fallback) | 14,00 m | flag `heading_invalido` |

Leitura dos casos:

- **P-01/P-02 (alvo a 10 m).** O alvo exato a 10 m cai em v = 491,395 px (y = 0,454995); com y arredondado a 0,455 a projeção devolve 10,000 m. Em P-01 só a latitude muda; em P-02 só a longitude.
- **P-03/P-04 (sinal da rotação).** Esperado: distância 10,198 m e azimute 11,31° (P-03) e 101,31° (P-04). Obtido 10,199 m / 11,32° e 10,195 m / 101,34°. A diferença vem do arredondamento a 7 casas. Com heading 90°, "direita" é sul: a latitude diminui.
- **P-05.** A 35 m o arredondamento de y a 4 casas já desloca a estimativa em 3,4 cm e 1° de inclinação desloca mais de 11 m (tabela 1.4).
- **P-07 a P-10.** Incerteza = 4,0 + 10,0: o objeto está em algum ponto do círculo de 10 m ao redor da câmera.
- **Reprojeção.** Piso (10; 2) → pixel (1231,727; 491,395) → piso (10,000000; 2,000000).
- **Tolerância sugerida para o teste T05:** 0,05 m na distância projetada e 2 cm na conferência geodésica.

## 3. Catálogo de casos de associação (R1 T05) — SINTÉTICO

### 3.1 Regra de decisão proposta (`assoc-v0`)

Parâmetros (todos propostas a calibrar): raio `r` = 8 m (R1; só vale depois do teste de localização); incerteza máxima para decisão automática `U_auto` = 8 m; diferença máxima de heading 45°; afastamento lateral máximo entre corredores de captura 3,5 m; raio de deslocamento de entulho `r_mov` = 20 m.

1. **Idempotência.** Detecção já vinculada devolve a decisão anterior, sem novo vínculo nem evento.
2. **Candidatas.** Ocorrências do mesmo `tenant_id` e do mesmo tipo, dentro de `ST_DWithin(estimate_point, candidate_point, r)`. Nunca consultar outro tenant. Ocorrência criada por outra detecção da mesma foto e execução não é candidata: duas caixas na mesma imagem são objetos distintos.
3. **Qualidade insuficiente** (flag de fallback, incerteza nula ou acima de `U_auto`): buscar com `r + uncertainty_m`. Havendo candidata → **revisão humana**. Sem candidata → **nova ocorrência** em `candidate`, com a flag.
4. **Qualidade suficiente, nenhuma candidata em `r`:** **nova ocorrência**. Exceção para entulho: candidata entre `r` e `r_mov` → **revisão** (possível deslocamento).
5. **Duas ou mais candidatas em `r`:** **revisão**. Não escolher a mais próxima.
6. **Exatamente uma candidata:**
   - `verified_closed` e foto capturada depois da verificação → **revisão** (candidata a reabertura). Foto anterior → **associar** como evidência histórica, sem mudar estado.
   - `repair_reported` e foto capturada depois do reporte → **revisão** (reparo contestado). Foto anterior → **associar** como histórica.
   - heading difere mais de 45° de todas as observações já vinculadas → **revisão**.
   - corredor de captura afastado mais de 3,5 m, ou via diferente quando houver esse dado → **revisão**.
   - caso contrário → **associar**.
7. **Concorrência.** Os passos 1 a 6 rodam em uma transação com lock por (tenant, classe), como pede o R1.

"Revisão" não cria ordem de serviço nem une nada: registra a pendência com as candidatas e o motivo. Onde essa pendência é gravada é pergunta aberta (seção 7).

### 3.2 Casos

Convenções: coordenadas em metros (E; N) a partir de P0 e em graus. Salvo indicação, tenant `T-A`, classe buraco, via norte–sul, heading 0°, `accuracy_m` 4,0, incerteza 4,29 m, mesmo corredor de captura, ocorrência existente `O1` em P0 no estado `confirmed`. Distâncias são Vincenty sobre as coordenadas arredondadas.

| ID | Entrada | Distância conferida | Decisão esperada | Justificativa |
|---|---|---|---|---|
| A-01 | Detecção a 7,9 m, azimute 60°: (6,842; 3,950) = −23,5504643; −46,6332330 | 7,901 m (Haversine 7,899) | **Associar** a O1 | Dentro do raio, candidata única, mesma direção e corredor. |
| A-02 | Detecção a 8,1 m, azimute 60°: (7,015; 4,050) = −23,5504634; −46,6332313 | 8,101 m (Haversine 8,100) | **Nova ocorrência** | Fora do raio. A fronteira é dura em `assoc-v0`. |
| A-01N / A-02N | Mesmo teste no eixo norte: −23,5504287 e −23,5504269, lon −46,6333000 | 7,897 m e 8,096 m (Haversine 7,928 e 8,128) | Associar / nova | Eixo em que Haversine mais diverge (+3,2 cm). |
| A-01E / A-02E | Mesmo teste no eixo leste: lon −46,6332226 e −46,6332207, lat −23,5505000 | 7,903 m e 8,097 m (Haversine 7,890 e 8,083) | Associar / nova | Confere a escala de longitude. |
| A-03 | Tenant `T-B`, detecção exatamente em P0 (0 m de O1, que é de `T-A`). `T-B` não tem ocorrências | 0,000 m | **Nova ocorrência em T-B** | Nunca associar entre tenants. O1 não pode aparecer nem como candidata, nem em revisão, nem em log de T-B. |
| A-04 | Cruzamento. Veículo na via leste–oeste (heading 90°); detecção em (5; 0) = −23,5505000; −46,6332510. O1 só tem observações com heading 0° | 5,003 m | **Revisão** | Candidata única, mas direção difere 90° (> 45°). |
| A-05 | Vias paralelas. O1 foi vista da câmera C1 (0; −10) = −23,5505903; −46,6333000. Nova detecção em (7; 2) = −23,5504819; −46,6332314, vista da câmera C2 (7; −8) = −23,5505722; −46,6332314, heading 0° | 7,285 m; corredores afastados 7,000 m | **Revisão** | Dentro do raio e mesma direção, mas corredor afastado mais de 3,5 m. Sem dado de via, só esse sinal separa as pistas. |
| A-06 | Duas cavidades. O1 em P0 e O2 em (0; 3) = −23,5504729; −46,6333000. Detecção em (0,5; 1,5) = −23,5504865; −46,6332951 | O1–O2 3,001 m; detecção a 1,577 m de O1 e 1,587 m de O2 | **Revisão** | Duas candidatas no raio; não unir. |
| A-06b | Sem ocorrências. Uma mesma foto traz duas detecções de buraco, em P0 e em (0; 3) | 3,001 m | **Duas novas ocorrências** | Caixas distintas na mesma imagem são objetos distintos; a segunda não se associa à ocorrência criada pela primeira. |
| A-07 | Lados opostos. O1' em (1,75; 0) = −23,5505000; −46,6332829, vista com heading 0°. Detecção em (−1,75; 1) = −23,5504910; −46,6333171, vista com heading 180° | 3,631 m | **Revisão** | Dentro do raio, direção difere 180°. Pode ser o mesmo buraco em rua estreita ou outro na faixa oposta. |
| A-08 | Baixa qualidade. Detecção em (0; 5) = −23,5504549; −46,6333000 com `accuracy_m` 14 (passa no gate de captura de 15 m) | 4,995 m; incerteza 14,08 m | **Revisão** | Incerteza acima de `U_auto`; há candidata no raio ampliado de 22,08 m. |
| A-08b | Igual a A-08, mas a única ocorrência do tenant está em (0; 35) = −23,5501840; −46,6333000 | 30,003 m | **Nova ocorrência** (com flag) | Nenhuma candidata no raio ampliado de 22,08 m. |
| A-09 | Concorrentes. Sem O1; existem O1'' em (0; 2) = −23,5504819; −46,6333000 e O2'' em (0; −7) = −23,5505632; −46,6333000. Detecção em P0 | 2,005 m e 7,000 m; O1''–O2'' 9,004 m | **Revisão** | Duas candidatas no raio, embora uma esteja bem mais perto. |
| A-10 | Mesma `detection_id` do caso A-01 processada de novo (retry do job) | — | **Associar** (decisão idêntica) | Idempotente: um vínculo, um evento, contagem de observações inalterada. |
| A-10b | Reprocessamento da mesma foto com outra execução gera nova `detection_id` para o mesmo objeto | — | **Associar** | Vincula à mesma ocorrência, mas não conta como nova passagem (contar por foto distinta). |
| A-11 | Dois workers. Sem ocorrências. D1 (foto 1) em P0 e D2 (foto 2) em (0; 2) = −23,5504819; −46,6333000, processadas ao mesmo tempo | 2,005 m | Uma **nova** e uma **associar** | Resultado final: 1 ocorrência, 2 observações, 1 evento de criação, em qualquer ordem. Sem lock, as duas criariam ocorrência. |
| A-11b | Dois workers processam a mesma `detection_id` (lease vencido) | — | **Associar** uma vez | A unicidade ocorrência/detecção garante um vínculo; o segundo recebe a decisão existente. |
| A-12 | Reaparecimento. O1 em `verified_closed`. Detecção em (3; 0) = −23,5505000; −46,6332706, capturada 10 dias depois da verificação | 3,002 m | **Revisão** (candidata a reabertura) | Não reabre nem cria ocorrência sozinha. O operador decide `reabrir`. |
| A-12b | Igual a A-12, mas a foto foi capturada antes do reporte de reparo e subiu atrasada (fila offline) | 3,002 m | **Associar** como histórica | Evidência anterior ao reparo não é reaparecimento. Estado inalterado. |
| A-13 | Entulho. Ocorrência de entulho em (4; 0) = −23,5505000; −46,6332608. Detecção de entulho em (4; 12) = −23,5503916; −46,6332608 | 12,005 m | **Revisão** (possível deslocamento) | Fora de `r`, dentro de `r_mov` = 20 m. |
| A-13b | Mesma geometria de A-13, classe buraco | 12,005 m | **Nova ocorrência** | Buraco não se desloca. |
| A-14 | O1 (buraco) em P0; detecção de entulho em P0 | 0,000 m | **Nova ocorrência** de entulho | Classe diferente não é candidata. |

Invariantes a testar em todos os casos: nenhuma detecção vinculada a duas ocorrências ativas; nenhuma linha de outro tenant lida ou gravada; toda decisão gera evento com regra, versão, raio, candidatas e motivo; rollback não deixa vínculo órfão.

## 4. Regra de prioridade (R1 §4, T06)

### 4.1 Fórmula

`bruto = 35·g + 20·c + 15·p + 20·i + 10·r`, com gravidade `g`, classe/via `c`, proximidade de equipamento público `p`, idade `i` e reincidência `r`, cada um em [0, 1]. `score` = `bruto` arredondado para inteiro, de 0 a 100.

- **Idade:** `i = min(dias/30; 1)`, dias fracionários desde `first_seen_at`. Idade negativa (relógio errado) vira 0.
- **Reincidência:** `r = min(n; 3)/3`, com `n` = observações confirmadas.
- **Pesos:** inteiros, não negativos, soma exatamente 100; senão a configuração é rejeitada.
- **Fator fora de [0, 1] ou não finito:** rejeitado, não truncado.
- **Fator desconhecido:** entra com o valor neutro e é listado em `unknown_factors` no resultado e em `priority_factors`.

### 4.2 Casos resolvidos (SINTÉTICO)

| ID | Entrada | Bruto | Score | Observação |
|---|---|---:|---:|---|
| S-01 | todos os fatores 0 | 0,0000 | 0 | |
| S-02 | todos os fatores 1 | 100,0000 | 100 | |
| S-03 | todos desconhecidos | 50,0000 | 50 | cinco fatores sinalizados |
| S-04 | gravidade desconhecida, demais 1 | 82,5000 | 83 | `round()` do Python daria 82 |
| S-05 | gravidade desconhecida, demais 0 | 17,5000 | 18 | sinalizado; não é zero |
| S-06 | pesos 35/20/15/20/15 (soma 105) | — | rejeitado | `pesos_invalidos` |
| S-07 | pesos 35/20/15/20/9 (soma 99) | — | rejeitado | `pesos_invalidos` |
| S-08 | pesos 45/20/15/20/0 (soma 100), fatores 1 | 100,0000 | 100 | redistribuição válida |
| S-08b | pesos 40/20/15/30/−5 (soma 100) | — | rejeitado | peso negativo |
| S-09 | peso 35,0 (float) | — | rejeitado | só inteiro |
| S-10 | idade = 1,2 | — | rejeitado | `fator_invalido` |
| S-11 | g = 0,5; p = 1; demais 0 | 32,5000 | 33 | `round()` do Python daria 32 |
| S-12 | g = 0,7; c = 1; p desconhecido; 15 dias; 2 observações | 68,6667 | 69 | proximidade sinalizada |

Idade isolada (demais 0): 0 dia → 0; 15 dias → 10; 30 dias → 20; 45 dias → 20; −1 dia → 0. Reincidência isolada: 0 obs → 0; 1 → 3 (bruto 3,3333); 2 → 7 (6,6667); 3 → 10; 5 → 10.

### 4.3 Ambiguidades do R1 e resolução proposta

| # | Ambiguidade | Opções calculadas | Proposta |
|---|---|---|---|
| 1 | Valor "neutro" do fator desconhecido | S-04: neutro 0 → 65; neutro 0,5 → 83; renormalizar pelos conhecidos → 100. S-05: 0 / 18 / 0 | **0,5**. Não favorece nem pune a falta de dado e mantém a escala. O teste "todos 0 → 0" vale só com fatores conhecidos. |
| 2 | Arredondamento | meio para cima × meio para o par: divergem em S-04 e S-11 | **Meio para cima, em decimal**, para o painel e o worker darem o mesmo inteiro. |
| 3 | Reincidência | `min(n;3)/3` (1 obs → 3 pontos) × `(n−1)/2` (1 obs → 0; 2 → 0,50; 3 → 1,00) | `min(n;3)/3`, leitura literal. A alternativa trata a primeira observação como não reincidente; decidir. |
| 4 | O que conta como "observação confirmada" | por detecção, por foto ou por passagem (turno) | Contar fotos distintas de turnos distintos em ocorrência confirmada. Reprocessamento não conta (caso A-10b). |
| 5 | "Classe/via" é um fator só | não há regra para combinar classe e tipo de via | Tabela por município (classe × tipo de via → 0..1), versionada com os pesos. Sem tipo de via confiável: desconhecido. |
| 6 | Escala da gravidade | o R1 diz "classificação visual humana", sem níveis | Três níveis (baixa 0, média 0,5, alta 1) dados na revisão; antes da revisão, desconhecido. Todo candidato novo nasce com gravidade sinalizada. |
| 7 | Início e fim da idade | `first_seen_at`, confirmação ou reabertura; congela em `repair_reported`? | Desde `first_seen_at`; após reabertura, desde o evento de reabertura; congelar ao reportar reparo. |
| 8 | A idade depende de "agora" | `score(factors, weights)` não recebe relógio | Calcular `i` fora e passar em `factors`; registrar o instante de referência. A prioridade gravada envelhece: recalcular na lista do dia. |

Prioridade não é instrumento de multa ou sanção (R1).

## 5. Verificação de reparo e reabertura — tabela de decisão

"Cobre a área" = o ponto da ocorrência cai na faixa calibrada da câmera naquela foto. Exemplos (SINTÉTICO, ocorrência em P0, faixa 3–20 m e ±6 m): câmera em (0; −10), heading 0° → frente 10,00 m, dentro; câmera em (0; −30) → 30,00 m, fora; câmera em (8; −10) → lateral −8,00 m, fora; câmera em (0; 10) com heading 180° ou em (−10; 0) com heading 90° → dentro da faixa, mas direção diferente da observação original (não basta).

| # | Estado | Foto posterior ao evento de referência? | Cobre a área, direção ≤ 45° da original, foto `processed` sem flag de qualidade? | Detecção da classe no raio? | Resultado automático | Decisão humana possível |
|---|---|---|---|---|---|---|
| V1 | `repair_reported` | sim (após o reporte) | sim | não | Cria **candidato a verificação** com par antes/depois | confirmar → `verified_closed`; rejeitar; pedir retorno |
| V2 | `repair_reported` | sim | sim | sim | **Revisão: reparo contestado** (regra 6) | manter reportado, devolver à execução ou rejeitar a detecção |
| V3 | `repair_reported` | sim | não (sem cobertura, outra direção, foto com falha ou baixa qualidade) | não | Nada. Ausência de detecção sem cobertura não é evidência | — |
| V4 | `repair_reported` | não (foto anterior, upload atrasado) | qualquer | qualquer | Vincula como evidência histórica, se houver detecção | — |
| V5 | `repair_reported` | sem foto posterior | — | — | Nada. `verificar` é recusado sem candidato V1 (T06) | — |
| V6 | qualquer estado anterior a `repair_reported` | — | sim | não | Nada. Não inferir reparo sem reporte | — |
| V7 | `verified_closed` | sim (após a verificação) | — | sim, candidata única | **Revisão: candidata a reabertura** (caso A-12) | `reabrir` → `reopened`, nova evidência e versão; ou rejeitar |
| V8 | `verified_closed` | não | — | sim | Vincula como histórica (caso A-12b) | — |
| V9 | `verified_closed` | sim | sim | não | Nada (pode constar como passagem limpa) | — |

Nenhuma linha fecha ou reabre ocorrência sem ação humana. "Sem detecção" exige saber que a foto foi processada pela execução ativa e terminou com zero detecções; foto em `privacy_failed` ou `failed` nunca conta.

## 6. Protocolo de bancada de calibração (plano; nada foi executado)

1. **Pré-requisitos:** Gate 0 ou autorização de prova; área segura e autorizada; kit com suporte fixo; perfil de câmera versionado (altura, inclinação, intrínsecos, resolução).
2. **Pontos de controle:** no mínimo 30 alvos, distribuídos na faixa a calibrar em distância e posição lateral. Coordenada de referência por método independente do aparelho, com o erro de referência declarado por ponto.
3. **Passagens:** dois sentidos e pelo menos dois dias; espaçamentos de 5, 10 e 20 m (T05). Registrar `accuracy_m`, heading, velocidade e Δt de cada foto.
4. **Duas séries por ponto:** caixa marcada à mão (isola a geometria) e caixa do detector (erro de ponta a ponta).
5. **Elegibilidade definida antes de medir:** estimativa sem flag de fallback. Não excluir ponto depois de ver o erro.
6. **Erro:** distância geodésica horizontal entre estimativa e referência, mesma função do `geography`.
7. **Relatório:** total de tentativas, elegíveis e taxa de elegibilidade; mediana e P90 dos elegíveis; mediana e P90 de todos (não elegíveis com a posição da câmera); erro por faixa de distância; precisão GNSS; erro de referência; motivos de inelegibilidade.
8. **Percentil:** declarar o método. Em lista SINTÉTICA de 30 erros (1,00 a 14,05 m), a mediana deu 7,525 m; o P90 por posto mais próximo (27º valor) deu 12,70 m e por interpolação linear 12,745 m. Proposta: posto mais próximo. Exemplo de taxa: 30 elegíveis em 36 tentativas = 83,3 %.
9. **Metas propostas pelo R1 (não são resultados):** mediana ≤ 5 m e P90 ≤ 12 m na amostra elegível. Com 30 pontos, o P90 depende dos 3 piores; informar o tamanho da amostra junto.
10. **Se não cumprir:** ocorrência aproximada com revisão e raio adaptativo (R1). Rever `r`, `U_auto` e a faixa calibrada com os dados.

## 7. Contrato, inconsistências e perguntas

### 7.1 Campos que preciso do A2 (proposta; nenhum contrato foi alterado)

| Onde | Campo | Para quê |
|---|---|---|
| `camera_profiles` | `focal_px` ou HFOV, `cx`, `cy`, distorção; `roll`, desvio de guinada; `range_min_m`, `range_max_m`, `lateral_max_m`; `sigma_pitch_deg`, `sigma_heading_deg` | Fórmulas 1.3–1.5. "FOV/intrinsics" e "pitch" não bastam. |
| `photos` / metadata | `heading_accuracy_deg`; origem do heading (GNSS ou bússola); heading ausente como nulo, não 0,0 | Validar a hipótese 3. Confirmar com A1 o que o Android entrega. |
| `detections` | `uncertainty_m` anulável; `position_method`; vocabulário fechado de `quality_flags` | Fallback e "incerteza desconhecida" (T05). |
| `occurrences` | `reported_repair_at`, `verified_at`, `reopened_at` (ou garantia de derivação por evento); regra de atualização de `estimate_point` | Regras 6, V1–V9 e idade. |
| `occurrence_observations` | valores de `link_type` (observação, histórica, verificação, reabertura); unicidade de detecção entre ocorrências ativas | "Uma detecção não cria duas ordens ativas"; contagem de reincidência. |
| pendência de revisão | lugar para gravar decisão "revisão" com candidatas e motivo, sem criar ocorrência | Regras 3 a 6. Não existe no schema do R1. |
| `AssociationDecision` | `decision`, `occurrence_id`, `candidate_ids`, `reason_codes`, `rule_version`, `radius_m` | O R1 cita o tipo e não define os campos. |
| `PriorityResult` / `PriorityFactors` | `unknown_factors`; instante de referência da idade | Seção 4. |
| execução | como saber a execução de detecção ativa de uma foto e que ela terminou com zero detecções | V1, V3, V9. |
| via | `via_ref` ou segmento, se o map matching do R1.1 for adotado | Casos A-05 e A-07. |

### 7.2 Inconsistências e lacunas no R1 / R1.1

1. **Raio de 8 m × meta de localização.** Modelo ilustrativo (erro 2D isotrópico com mediana 5 m; não é medição): P90 = 9,11 m, dentro da meta, mas duas estimativas independentes do mesmo buraco ficam a até 8 m em só 58,8 % dos casos; contra um ponto exato, 83,0 %. Para 90 % seria preciso raio de 12,89 m. Cumprir a meta não garante que o raio de 8 m consolide passagens repetidas.
2. **Gate de captura × associação.** O R1 aceita fix com precisão até 15 m e idade até 2 s (16,4 m a 8,2 m/s); o raio é 8 m. Parte das fotos aceitas não permite associação automática.
3. **Fallback.** `PositionEstimate` tem lat/lon opcionais, mas o §4 manda mostrar a posição de captura como estimativa. Proposta: preencher com a captura e distinguir por `method`.
4. **T05 fixa 7,9/8,1 m**, mas o raio só vale "após teste de localização". Os testes devem ser parametrizados por `r ± 0,1 m`.
5. **Janela temporal** citada no §2 (passo 6) e no §4 sem valor.
6. **Via e sentido** são critérios (R1 §4, R1.1 §2) sem campo no schema.
7. **"Candidato para revisão"** (§2, passo 6): não fica claro se é ocorrência em `candidate` ou associação pendente.
8. **Estados.** Sem transição definida a partir de `reopened` nem após rejeição de verificação; `reported_repair_at` (§4) não existe na tabela; nova detecção sobre ocorrência `rejected` não tem regra (risco de recriar o mesmo falso positivo a cada passagem).
9. **Prioridade.** Neutro, arredondamento, reincidência, classe/via, gravidade e relógio da idade (seção 4.3).
10. **Atualização de `estimate_point`** e de `uncertainty_m` da ocorrência ao associar: não especificada.
11. **Calibração.** R1 §8 dá "calibração T05" ao A3 e T05 ao A4; `docs/protocols/calibration.md` não tem dono claro.
12. **Percentil** da meta P90 sem método definido.

### 7.3 Perguntas ao integrador

1. Neutro = 0,5 e arredondamento meio para cima: aprovados?
2. Reincidência: `min(n;3)/3` ou `(n−1)/2`? Contar por foto de turnos distintos?
3. Com duas ou mais candidatas, sempre revisão (buracos vizinhos irão para revisão em toda passagem), ou admitir regra de dominância depois da bancada?
4. "Revisão" grava pendência sem ocorrência, ou cria ocorrência em `candidate`?
5. Detecção sobre ocorrência `rejected`: suprimir por um período ou criar novo candidato?
6. Via/sentido: aceitar o corredor de captura (3,5 m) como sinal provisório, ou esperar `via_ref`?
7. Janela temporal e `r_mov` do entulho: quais valores iniciais?
8. Quem é dono do protocolo de calibração, A3 ou A4?
9. O script de verificação deve entrar no repositório em T05 como teste, ou continuar fora?
10. Compensação `speed_mps·Δt` e redução do limite de idade do fix: levar ao A1 e ao A2?
