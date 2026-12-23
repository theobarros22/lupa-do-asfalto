# Lupa do Asfalto — casos geoespaciais, associação e regra de prioridade

- **Tarefa:** T00 (preparação de T05/T06)
- **Agente:** A4 — Geodados/Fluxo
- **Status:** PROPOSTA, não congelada (Gate 0 pendente). Nenhum código de produto foi criado.
- **Data:** 2026-12-22
- **Commit base:** bad80f6; revisão 2 sobre e9dce5d; revisão 3 sobre e48d0c5 (correções E-06 e E-11 a E-18), conforme o [ADR-0002](../../adr/ADR-0002-decisoes-de-contrato-para-t01.md), que prevalece em caso de conflito
- **Fontes:** R1 §2, §3, §4, T05, T06; R1.1 §4, §5; handoff (prompt do A4).

> **SINTÉTICO.** Todos os valores numéricos deste documento são sintéticos e calculados por script. Não há medição de campo, calibração real, PostGIS executado nem resultado de bancada. As metas do R1 aparecem como propostas, não como resultados.

## 0. Como os números foram obtidos

Script de rascunho, fora do repositório e não versionado: `/home/claude/scratch/a4/verifica_a4.py` (Python 3.13.18, só biblioteca padrão). Reproduzir: `python3 /home/claude/scratch/a4/verifica_a4.py`. SHA-256 do script `a194c9c4…2aba0`; da saída `29c2ed19…fc46d`. A saída completa segue na devolução ao integrador.

Os números da revisão 2 (A-01/A-02 com câmera declarada, A-15 a A-17, P-11 a P-14, S-12b a S-18) vêm de `/home/claude/scratch/a4/verifica_a4_r2.py`, que reaproveita as funções do primeiro sem alterá-lo:

- script: SHA-256 `01609f2b7a0ee268172a69ebcea5f2e405bcdc09284804008fb897af937e5ea2`
- saída: SHA-256 `65963ef3a4f5790e01203fe02176d5bacf7c73a18b7cd39494416da0d3c9cb52`

Os números da revisão 3 (incerteza de P-11 e P-12, que substitui a da revisão 2, limites de `accuracy_m`, A-17d, A-18, A-18b e S-19) vêm de `/home/claude/scratch/a4/verifica_a4_r3.py`:

- script: SHA-256 `a3f5a6349b495d2c0eccf7e50da5961ff9f0dc8614a3872e60f9b15b0c99b79e`
- saída: SHA-256 `7a493e6c7e111735b3d52a18f2537821082ef44be76f954670f4a17368b6f9f7`

- **Distância:** inversa de Vincenty no elipsoide WGS84, implementada no script. Controle: linha Flinders Peak–Buninyong, valor publicado 54 972,271 m, obtido 54 972,271 m. Fonte: ICSM, [GDA Technical Manual v2.4](https://icsm.gov.au/sites/default/files/2017-09/gda-v_2.4_0.pdf), cap. 4, p. 18; mesmo valor no [GDA2020 Technical Manual v1.1.1](https://icsm.gov.au/sites/default/files/GDA2020TechnicalManualV1.1.1.pdf), tabela 5.1, p. 51 (consultados em 2026-12-22). Os manuais definem o datum sobre o GRS80, não o WGS84; recalculada no GRS80, a linha difere 0,0001 mm, então o controle vale para os dois. É a geodésica do mesmo elipsoide que o `geography` do PostGIS usa por padrão; a igualdade com o `ST_Distance`/`ST_DWithin` reais **não foi verificada** (sem PostGIS neste ambiente) e fica para T05.
- **Haversine** (R = 6 371 008,8 m) foi calculada em paralelo. Na latitude dos exemplos, para 8 m: +0,400 % no eixo norte–sul, +0,118 % a 45°, −0,165 % no eixo leste–oeste. São até 3,2 cm em 8 m. Um teste de fronteira com margem menor que isso daria resultado diferente conforme a fórmula.
- **Coordenadas** arredondadas a 7 casas decimais (1,11 cm em latitude; 1,02 cm em longitude). Por isso as distâncias conferidas diferem do valor nominal em até cerca de 1 cm.
- **Ponto base sintético P0:** lat −23,5505000, lon −46,6333000 (o mesmo do exemplo de metadata do R1). Nele: 110 751,774 m por grau de latitude e 102 102,072 m por grau de longitude.
- **Vocabulário (D-01):** "entulho" no texto é a classe `descarte_irregular` do contrato; "buraco" é `buraco`.

## 1. Método inicial de localização do objeto (R1 §4)

### 1.1 Entradas

| Origem | Campos |
|---|---|
| Captura (`photos`) | `capture_point` (lat, lon), `accuracy_m`, `heading_deg`, `speed_mps`, `captured_at`, `gps_at`, `width`, `height`; opcionais (D-12): `fix_age_ms`, `heading_accuracy_deg`, `heading_source` |
| Detecção | `bbox` normalizada (x_min, y_min, x_max, y_max), y para baixo, origem no canto superior esquerdo |
| Calibração (`camera_profiles`) | altura `h`, inclinação para baixo `θ`, distância focal em pixels `f` (ou HFOV), ponto principal (cx, cy), faixa calibrada [d_min, d_max] e limite lateral |

### 1.2 Hipóteses

1. Piso plano e horizontal entre a câmera e o objeto, na altura da base do veículo.
2. Câmera pinhole calibrada, sem distorção residual, sem rolagem, eixo óptico alinhado ao eixo do veículo.
3. `heading_deg` é a direção do eixo do veículo, em graus a partir do norte verdadeiro, sentido horário, domínio [0, 360). Em curva isso é falso.
4. A posição GNSS, avançada pela idade do fix (seção 1.5), é a posição da câmera no instante da foto (antena e câmera no mesmo aparelho). O avanço supõe trajetória reta e velocidade constante desde o fix.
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

`uncertainty_m = raiz(accuracy_m² + σ_long² + σ_transv²)`, com `σ_long = h/sen²δ · σ_θ` (δ = atan(h/frente)) e `σ_transv = (distância + s) · σ_ψ`, em que `s` é o avanço da câmera desde o fix (seção 1.5, E-16). Os dois termos transversais se somam antes do quadrado porque vêm do mesmo erro de heading. Os valores de σ_θ e σ_ψ vêm da calibração; nos exemplos usei σ_θ = 1° e σ_ψ = 5° (SINTÉTICO). Não inclui erro do plano do piso nem do detector. A bancada (seção 6) deve substituir essa fórmula por erro medido por faixa de distância.

**Por que a soma é quadrática aqui e linear no fallback (proposta, não medida).** Com projeção, os três termos são tratados como erros aleatórios, independentes e de média zero em torno do ponto estimado; por isso a raiz da soma dos quadrados. Sem heading, a posição mostrada é a da câmera. A distância até o objeto e o deslocamento desde o fix passam a ser afastamentos de tamanho conhecido e direção desconhecida, não ruído em torno de zero. Eles podem se alinhar, então são somados: `uncertainty_m = accuracy_m + distância no piso + speed_mps × idade do fix`. É uma escolha conservadora pela desigualdade triangular. Não é limite máximo, porque `accuracy_m` também é estimativa.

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
| heading nulo, não finito ou fora de [0, 360) | `heading_invalido` | posição da câmera, sem avanço; incerteza = `accuracy_m` + distância no piso + `speed_mps` × idade do fix (soma linear, seção 1.4) |
| `y_max` na borda inferior da imagem | `bbox_cortada_embaixo` | calcula, mas marca: a distância fica superestimada |
| perfil sem calibração registrada | `calibracao_ausente` | posição da câmera; incerteza desconhecida |
| `accuracy_m` acima de 8 m, até os 15 m do gate (E-11) | `gps_baixa_qualidade` | calcula; não permite associação automática (seção 3) |
| idade do fix ou velocidade ausente (E-16) | `fix_defasado` | calcula sem avanço; incerteza nula (proposta); não permite associação automática. Idade acima de 2 s não chega: o aparelho descarta como `fix_velho` (E-10) |
| entulho fora da pista (lateral) | `projecao_lateral_aproximada` | calcula; tratar como aproximação (R1 §4) |

`position_method` (D-03) vale `capture_point` no fallback, `ground_plane_v0` no cálculo normal e `manual` quando uma pessoa corrige o ponto (`corrigir`). É gravado em `detections` e `occurrences`. O GPS bruto da câmera fica sempre em `photos.capture_point`, separado da estimativa.

Defasagem captura/GPS: no exemplo do R1 (8,2 m/s, 123 ms) o veículo anda 1,009 m entre o fix e a foto. No limite do gate do R1 (fix de até 2 s) seriam 16,4 m a 8,2 m/s e 2,78 m a 5 km/h.

**Compensação (D-20).** O fix de até 2 s é mantido. Com heading válido, a posição da câmera avança `s = speed_mps × idade do fix` ao longo do heading antes da projeção: `E = (s + frente)·sen ψ + direita·cos ψ` e `N = (s + frente)·cos ψ − direita·sen ψ`. Sem heading válido não há avanço, e `s` soma na incerteza. A idade vem de `fix_age_ms` (relógio monotônico, medido na exposição da imagem, D-12 e E-10). Se ela ou a velocidade faltar, não há avanço nem associação automática (E-16); `captured_at − gps_at` não a substitui. O avanço não altera `photos.capture_point`. P-01 a P-10 usam idade 0; P-11 a P-14 (seção 2.1) usam idade maior que 0.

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

### 2.1 Compensação do deslocamento desde o fix (D-20) — SINTÉTICO

Mesmo perfil. Fix em P0. Em P-11 a P-13 a bbox é a de P-01 (objeto a 10 m) e `accuracy_m` = 4,0. Em P-14 a bbox é 0,47; 0,6677; 0,53; 0,7077 (objeto a 4 m) e `accuracy_m` = 3,0.

| ID | heading | speed; idade do fix | s | Saída (E; N) = lat; lon | Incerteza | `position_method` |
|---|---:|---|---:|---|---:|---|
| P-11 | 0° | 8,2 m/s; 2 000 ms | 16,400 m | (0; 26,400) = −23,5502616; −46,6333000 | 4,79 m | `ground_plane_v0` |
| P-12 | 90° | 8,2 m/s; 123 ms | 1,009 m | (11,008; 0) = −23,5505000; −46,6331922 | 4,31 m | `ground_plane_v0` |
| P-13 | nulo | 8,2 m/s; 2 000 ms | 16,400 m | P0 (fallback) | 4,0 + 10,0 + 16,4 = 30,40 m | `capture_point` |
| P-14 | nulo | 1,4 m/s; 500 ms | 0,700 m | P0 (fallback) | 3,0 + 4,0 + 0,7 = 7,70 m | `capture_point` |

Com heading, o erro dele também desvia o avanço (E-16). Com σ_ψ = 5°, o termo `s · σ_ψ` vale 1,43 m em P-11 e 0,09 m em P-12; sem ele, a incerteza dos dois seria 4,29 m. Usar `heading_accuracy_deg` no lugar do σ_ψ da calibração, quando vier, é proposta.

## 3. Catálogo de casos de associação (R1 T05) — SINTÉTICO

### 3.1 Regra de decisão proposta (`assoc-v0`)

Parâmetros (todos propostas a calibrar): raio `r` = 8 m (R1; parâmetro, com valor final definido na bancada do T05, D-20); incerteza máxima para decisão automática `U_auto` = 8 m, inclusive (D-20; condição necessária, não suficiente); diferença máxima de heading 45°; afastamento lateral máximo entre corredores de captura 3,5 m; raio de deslocamento de entulho `r_mov` = 20 m.

1. **Idempotência.** Detecção já vinculada, ou já registrada em pendência, devolve a decisão anterior, sem novo vínculo nem evento.
2. **Candidatas.** Ocorrências do mesmo `tenant_id` e do mesmo tipo, dentro de `ST_DWithin(estimate_point, candidate_point, r)`. Nunca consultar outro tenant. Ocorrência criada por outra detecção da mesma foto e execução não é candidata: duas caixas na mesma imagem são objetos distintos (E-14).
   - **Rejeitadas (ADR-0002, E-15).** Ocorrências `rejected` da mesma classe entram na busca. Se houver alguma no raio usado (`r`, ou o ampliado da regra 3) → **revisão**, mesmo que exista outra candidata ativa. Prevalece sobre as regras 4 a 6 e impede a criação de ocorrência.
3. **Qualidade insuficiente** (flag de fallback, `gps_baixa_qualidade`, `fix_defasado`, incerteza nula ou acima de `U_auto`): buscar com `r + uncertainty_m` ou, se a incerteza for nula, com raio fixo de 20 m (E-18). Essa busca nunca associa. Havendo candidata → **revisão humana**. Sem candidata → **nova ocorrência** em `candidate`, com a flag.
4. **Qualidade suficiente, nenhuma candidata em `r`:** **nova ocorrência**. Exceção para entulho: candidata entre `r` e `r_mov` → **revisão** (possível deslocamento).
5. **Duas ou mais candidatas em `r`:** **revisão**. Não escolher a mais próxima.
6. **Exatamente uma candidata:**
   - `verified_closed` e foto capturada depois da verificação → **revisão** (candidata a reabertura). Foto anterior à verificação que chega depois dela → **associar** como evidência histórica, sem mudar estado, mesmo que seja posterior ao reporte de reparo (E-17).
   - `repair_reported` e foto capturada depois do reporte → **revisão** (reparo contestado). Foto anterior → **associar** como histórica.
   - heading difere mais de 45° de todas as observações já vinculadas → **revisão**.
   - corredor de captura afastado mais de 3,5 m, ou via diferente quando houver esse dado → **revisão**.
   - **mesma foto (ADR-0002, E-14):** outra detecção da mesma foto e execução também seria associada a essa ocorrência → a mais próxima é associada; as demais vão a **revisão**. Desempate proposto: menor `ordinal`. Exige que todas as detecções da execução estejam gravadas antes da associação.
   - caso contrário → **associar**.
7. **Concorrência.** Os passos 1 a 6 rodam em uma transação com lock por (tenant, classe), como pede o R1.

**Onde cada resultado é gravado (D-07, D-08, E-12, E-13 e regra de vínculo do ADR-0002).**

| Resultado | Gravação |
|---|---|
| Nova ocorrência ou associar | `occurrence_observations` com `link_type = observacao` |
| Associar como histórica | `occurrence_observations` com `link_type = historica`; estado inalterado |
| Revisão | uma linha em `review_items` (`kind`, `photo_id`, detecção, motivo, estado) e uma em `review_candidates` por ocorrência candidata. Não cria ocorrência, vínculo nem ordem de serviço |
| Revisão resolvida como a mesma ocorrência | vínculo `observacao`; se a decisão for `reabrir`, vínculo `reabertura` |
| Foto posterior sem detecção (V1) | `occurrence_photo_links` com `link_type = verificacao`, `run_id` e `model_version_id`, e pendência `kind = verificacao` com `photo_id` e sem detecção |

`UNIQUE (tenant_id, detection_id)` em `occurrence_observations`: uma detecção tem no máximo um vínculo. `unir` e `separar` movem o vínculo, e o histórico fica em `occurrence_events`.

**Pendência única (E-15).** Existe no máximo uma pendência aberta por ocorrência e `kind`. Uma passagem nova atualiza a existente. Depois de resolvida, outra passagem pode abrir uma nova. Com várias candidatas, o ADR não diz qual ocorrência é a chave; proposta: a rejeitada mais próxima e, se não houver, a candidata mais próxima.

| `kind` | Quando | Motivos |
|---|---|---|
| `associacao` | dúvida sobre a qual ocorrência a detecção pertence | os sete primeiros da lista abaixo |
| `reabertura` | detecção posterior a `verified_closed` (V7) | `possivel_reabertura` |
| `verificacao` | passagem limpa (V1) ou, por proposta, reparo contestado (V2) | nenhum em V1; `reparo_contestado` em V2 |

V1 e V2 dividem a mesma pendência. Se as duas ocorrerem, `reparo_contestado` prevalece (proposta).

Motivos propostos para `review_items` (lista a fechar no T01): `qualidade_insuficiente`, `proxima_de_rejeitada`, `candidatas_multiplas`, `mesma_foto`, `direcao_divergente`, `corredor_divergente`, `possivel_deslocamento`, `reparo_contestado`, `possivel_reabertura`. Se mais de um couber, grava-se o da primeira regra acionada, e os demais vão no evento.

### 3.2 Casos

Convenções: coordenadas em metros (E; N) a partir de P0 e em graus. Salvo indicação, tenant `T-A`, classe buraco, via norte–sul, heading 0°, `accuracy_m` 4,0, incerteza 4,29 m, mesmo corredor de captura, câmera 10 m antes do objeto e sem afastamento lateral (é essa distância que dá os 4,29 m), idade do fix 0, ocorrência existente `O1` em P0 no estado `confirmed`. Distâncias são Vincenty sobre as coordenadas arredondadas.

Câmera declarada onde a convenção não serve: em A-01, A-02, A-01E e A-02E ela está em E = 3 m, com corredor a 3 m do de O1 (limite 3,5 m) e objeto 10 m à frente e 3,84; 4,02; 4,90; 5,10 m à direita (limite 6 m). A incerteza passa a 4,30 m nos dois primeiros e 4,31 m nos dois últimos.

**Fronteira (D-19).** A-01 e A-02 e suas variantes são `r − 0,1 m` e `r + 0,1 m`, e o teste lê `r` da configuração. A regra não tem tolerância; o afastamento de 0,1 m existe só no teste. Nos três eixos, Vincenty e Haversine dão a mesma decisão.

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
| A-06b | Sem ocorrências. Uma mesma foto traz duas detecções de buraco, em P0 e em (0; 3) | 3,001 m | **Duas novas ocorrências** | Caixas distintas na mesma imagem são objetos distintos; a segunda não se associa à ocorrência criada pela primeira (E-14). |
| A-07 | Lados opostos. O1' em (1,75; 0) = −23,5505000; −46,6332829, vista com heading 0°. Detecção em (−1,75; 1) = −23,5504910; −46,6333171, vista com heading 180° | 3,631 m | **Revisão** | Dentro do raio, direção difere 180°. Pode ser o mesmo buraco em rua estreita ou outro na faixa oposta. |
| A-08 | Baixa qualidade. Detecção em (0; 5) = −23,5504549; −46,6333000 com `accuracy_m` 14 (passa no gate de captura de 15 m). Câmera em (0; −5), objeto 10 m à frente | 4,995 m; incerteza 14,08 m | **Revisão** | Incerteza acima de `U_auto`; há candidata no raio ampliado de 22,08 m. |
| A-08b | Igual a A-08, mas a única ocorrência do tenant está em (0; 35) = −23,5501840; −46,6333000 | 30,003 m | **Nova ocorrência** (com flag) | Nenhuma candidata no raio ampliado de 22,08 m. |
| A-09 | Concorrentes. Sem O1; existem O1'' em (0; 2) = −23,5504819; −46,6333000 e O2'' em (0; −7) = −23,5505632; −46,6333000. Detecção em P0 | 2,005 m e 7,000 m; O1''–O2'' 9,004 m | **Revisão** | Duas candidatas no raio, embora uma esteja bem mais perto. |
| A-10 | Mesma `detection_id` do caso A-01 processada de novo (retry do job) | — | **Associar** (decisão idêntica) | Idempotente: um vínculo, um evento, contagem de observações inalterada. |
| A-10b | Reprocessamento da mesma foto com outra execução gera nova `detection_id` para o mesmo objeto | — | **Associar** | Vincula à mesma ocorrência, mas não conta como nova passagem (contar por foto distinta). |
| A-11 | Dois workers. Sem ocorrências. D1 (foto 1) em P0 e D2 (foto 2) em (0; 2) = −23,5504819; −46,6333000, processadas ao mesmo tempo | 2,005 m | Uma **nova** e uma **associar** | Resultado final: 1 ocorrência, 2 observações, 1 evento de criação, em qualquer ordem. Sem lock, as duas criariam ocorrência. |
| A-11b | Dois workers processam a mesma `detection_id` (lease vencido) | — | **Associar** uma vez | A unicidade ocorrência/detecção garante um vínculo; o segundo recebe a decisão existente. |
| A-12 | Reaparecimento. O1 em `verified_closed`. Detecção em (3; 0) = −23,5505000; −46,6332706, capturada 10 dias depois da verificação | 3,002 m | **Revisão** (candidata a reabertura) | Não reabre nem cria ocorrência sozinha. O operador decide `reabrir`. |
| A-12b | Igual a A-12, mas a foto foi capturada antes do reporte de reparo e subiu atrasada (fila offline) | 3,002 m | **Associar** como histórica | Evidência anterior ao reparo não é reaparecimento. Estado inalterado. |
| A-12c | Igual a A-12, mas a foto foi capturada entre o reporte de reparo e a verificação e chegou depois do fechamento | 3,002 m | **Associar** como histórica | Foto anterior ao fechamento (E-17). Estado inalterado. |
| A-13 | Entulho. Ocorrência de `descarte_irregular` em (4; 0) = −23,5505000; −46,6332608. Detecção de `descarte_irregular` em (4; 12) = −23,5503916; −46,6332608 | 12,005 m | **Revisão** (possível deslocamento) | Fora de `r`, dentro de `r_mov` = 20 m. |
| A-13b | Mesma geometria de A-13, classe buraco | 12,005 m | **Nova ocorrência** | Buraco não se desloca. |
| A-14 | O1 (buraco) em P0; detecção de `descarte_irregular` em P0 | 0,000 m | **Nova ocorrência** de `descarte_irregular` | Classe diferente não é candidata. |
| A-15 | Mesma foto, câmera em (0; −10), heading 0°. D1 em (0; 1) = −23,5504910; −46,6333000 e D2 em (1,5; 3) = −23,5504729; −46,6332853. Só existe O1 | D1–O1 0,997 m; D2–O1 3,356 m; D1–D2 2,504 m | D1: **associar**. D2: **revisão** (`mesma_foto`, candidata O1) | No máximo uma detecção por foto e execução na mesma ocorrência. Incertezas 4,39 e 4,67 m, ambas suficientes. |
| A-15b | Igual a A-15, com D2 processada antes de D1 | idem | Idêntica a A-15 | O resultado não depende da ordem da fila. |
| A-15c | Igual a A-15, mas D1 e D2 vêm de fotos diferentes, com a mesma posição de câmera | idem | **Associar** as duas a O1 | A restrição é por foto e execução. |
| A-16 | O1 (buraco) está `rejected` em P0. Nova detecção de buraco em (2; 1) = −23,5504910; −46,6332804 | 2,236 m | **Revisão** (`proxima_de_rejeitada`, candidata O1) | Não recria o mesmo falso positivo. O1 continua `rejected`, e nenhuma ocorrência nasce. |
| A-16b | O1 `rejected` em P0; detecção na posição de A-02 | 8,101 m | **Nova ocorrência** | Fora do raio da rejeitada. |
| A-16c | Igual a A-16, com ocorrência ativa O2 em (0; 4) = −23,5504639; −46,6333000 | 2,236 m de O1; 3,607 m de O2 | **Revisão** (`proxima_de_rejeitada`, candidatas O1 e O2) | A rejeitada no raio impede a associação automática a O2. |
| A-16d | O1 `rejected` é buraco; detecção de `descarte_irregular` em (2; 1) | 2,236 m | **Nova ocorrência** | A regra vale só para a mesma classe (E-15). |
| A-16e | A-16 repetido em outro turno, com a pendência ainda aberta | 2,236 m | **Revisão**: atualiza a pendência existente | Total de 1 pendência aberta `associacao` para O1 e 0 ocorrências novas (E-15). |
| A-17 | Detecção de P-11 (heading 0°, 8,2 m/s, fix de 2 000 ms). O1 em (0; 26,4) = −23,5502616; −46,6333000 | 0,000 m com avanço; 16,402 m sem avanço | **Associar** | Sem a compensação, a detecção cairia em (0; 10) e criaria uma duplicata. |
| A-17b | Detecção de P-13: igual a A-17, sem heading | 26,403 m de P0 a O1 | **Revisão** (`qualidade_insuficiente`) | Incerteza 30,40 m; O1 está no raio ampliado de 38,40 m. |
| A-17c | Detecção de P-14, sem heading. O1 em (0; 4) = −23,5504639; −46,6333000 | 3,998 m | **Revisão** (`qualidade_insuficiente`) | A incerteza de 7,70 m cabe em `U_auto`, mas sem heading não dá para conferir direção nem corredor. |
| A-17d | Igual a A-17, mas sem `fix_age_ms` | 16,402 m, da projeção sem avanço (0; 10) a O1 | **Revisão** (`qualidade_insuficiente`) | Sem idade do fix não há associação automática (E-16). Incerteza nula; O1 está na busca de 20 m. |
| A-18 | Incerteza nula: detecção de P-06, em P0. O1 em (0; 15) = −23,5503646; −46,6333000 | 14,996 m | **Revisão** (`qualidade_insuficiente`) | Fora de `r`, dentro da busca fixa de 20 m (E-18). |
| A-18b | Detecção de P-05, em P0. Única ocorrência em (0; 35) = −23,5501840; −46,6333000 | 34,998 m | **Nova ocorrência** (com flag) | Fora dos 20 m. Como P-05 projeta a 35 m, pode ser o mesmo objeto: a busca fixa não elimina duplicatas. |

Invariantes a testar em todos os casos: nenhuma detecção com mais de um vínculo; no máximo uma associação automática por foto, execução e ocorrência; no máximo uma pendência aberta por ocorrência e `kind`; nenhuma associação automática com incerteza nula; nenhuma pendência com ocorrência criada por ela; nenhuma linha de outro tenant lida ou gravada; toda decisão gera evento com regra, versão, raio, candidatas e motivo; rollback não deixa vínculo órfão.

## 4. Regra de prioridade (R1 §4, T06)

### 4.1 Fórmula

`bruto = 35·g + 20·c + 15·p + 20·i + 10·r`, com gravidade `g`, classe/via `c`, proximidade de equipamento público `p`, idade `i` e reincidência `r`, cada um em [0, 1]. `score` = `bruto` arredondado para inteiro, de 0 a 100.

- **Idade:** `i = min(dias/30; 1)`, dias fracionários desde `first_seen_at` ou desde a última reabertura, congelada no reporte de reparo (D-05). Depois de `pedir_retorno`, volta a contar desde `first_seen_at`, incluindo o período congelado (E-17). Os instantes de reabertura e reparo vêm de `occurrence_events` (D-09). Idade negativa (relógio errado) vira 0.
- **Reincidência (D-05):** `r = min(n; 3)/3`, com `n` = turnos distintos com detecção vinculada. Várias fotos do mesmo turno, reprocessamento e pendência em revisão não aumentam `n`.
- **Gravidade (D-05):** 0, 0,5 ou 1, informada em `confirmar`; antes disso, desconhecida.
- **Pesos:** inteiros, não negativos, soma exatamente 100; senão a configuração é rejeitada.
- **Fator fora de [0, 1] ou não finito:** rejeitado, não truncado.
- **Fator desconhecido:** vale 0,5 e é sinalizado (D-04). `priority_factors` guarda `{value, known}` por fator, mais `reference_at`; para o desconhecido, `{value: 0.5, known: false}`.
- **Arredondamento (D-04):** meio para cima, em decimal.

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
| S-12 | g = 0,7; c = 1; p desconhecido; 15 dias; 2 turnos | 68,6667 | 69 | proximidade sinalizada. Testa só a fórmula: `confirmar` não aceita g = 0,7 |
| S-12b | como S-12, com g = 0,5 | 61,6667 | 62 | proximidade sinalizada |
| S-13 | 3 fotos vinculadas, todas do mesmo turno; demais 0 | 3,3333 | 3 | n = 1 |
| S-14 | 3 fotos vinculadas em 2 turnos; demais 0 | 6,6667 | 7 | n = 2 |
| S-15 | mesma foto reprocessada, 2 detecções vinculadas; demais 0 | 3,3333 | 3 | n = 1 (caso A-10b) |
| S-16 | 4 turnos; demais 0 | 10,0000 | 10 | satura em 3 |
| S-17 | reparo reportado no dia 12, prioridade lida no dia 40; demais 0 | 8,0000 | 8 | idade congelada em 12 dias |
| S-18 | reaberta no dia 40, lida no dia 46; demais 0 | 4,0000 | 4 | idade recomeça: 6 dias |
| S-19 | vista no dia 0, reparo reportado no dia 12, `pedir_retorno` no dia 14, lida no dia 20; demais 0 | 13,3333 | 13 | idade 20 dias; descontar o congelamento daria 18 dias e 12 |

Idade isolada (demais 0): 0 dia → 0; 15 dias → 10; 30 dias → 20; 45 dias → 20; −1 dia → 0. Reincidência isolada, em turnos distintos: 0 → 0; 1 → 3 (bruto 3,3333); 2 → 7 (6,6667); 3 → 10; 5 → 10.

### 4.3 Ambiguidades do R1 e situação após o ADR-0002

| # | Ambiguidade | Opções calculadas | Resolução | Situação |
|---|---|---|---|---|
| 1 | Valor "neutro" do fator desconhecido | S-04: neutro 0 → 65; neutro 0,5 → 83; renormalizar pelos conhecidos → 100. S-05: 0 / 18 / 0 | **0,5**. Não favorece nem pune a falta de dado e mantém a escala. O teste "todos 0 → 0" vale só com fatores conhecidos. | **Resolvido** (D-04) |
| 2 | Arredondamento | meio para cima × meio para o par: divergem em S-04 e S-11 | **Meio para cima, em decimal**, para o painel e o worker darem o mesmo inteiro. | **Resolvido** (D-04) |
| 3 | Reincidência | `min(n;3)/3` (1 obs → 3 pontos) × `(n−1)/2` (1 obs → 0; 2 → 0,50; 3 → 1,00) | `min(n;3)/3`. | **Resolvido** (D-05) |
| 4 | O que conta como "observação confirmada" | por detecção, por foto ou por passagem (turno) | Turnos distintos com detecção vinculada (S-13 a S-16). | **Resolvido** (D-05) |
| 5 | "Classe/via" é um fator só | não há regra para combinar classe e tipo de via | Tabela por município (classe × tipo de via → 0..1), versionada com os pesos. Sem tipo de via confiável: desconhecido. | **Aberto**: o ADR não trata; a tabela segue como proposta |
| 6 | Escala da gravidade | o R1 diz "classificação visual humana", sem níveis | Três níveis (baixa 0, média 0,5, alta 1) dados em `confirmar`; antes disso, desconhecido. Todo candidato novo nasce com gravidade sinalizada. | **Resolvido** (D-05) |
| 7 | Início e fim da idade | `first_seen_at`, confirmação ou reabertura; congela em `repair_reported`? | Desde `first_seen_at`; após reabertura, desde o evento de reabertura; congelar ao reportar reparo. | **Resolvido** (D-05, E-17), exceto ocorrência já reaberta que recebe `pedir_retorno`, **aberta** (seção 7.3) |
| 8 | A idade depende de "agora" | `score(factors, weights)` não recebe relógio | Calcular `i` fora e passar em `factors`; registrar `reference_at`. A prioridade gravada envelhece: recalcular na lista do dia. | **Resolvido** o registro (D-04); **aberto** quando recalcular |

Prioridade não é instrumento de multa ou sanção (R1).

## 5. Verificação de reparo e reabertura — tabela de decisão

O "evento de referência" é o último `reportar_reparo`, `verificar` ou `reabrir` em `occurrence_events` (D-09). As decisões usam as ações do contrato após o D-06: `verificar`, `reabrir` e `pedir_retorno` são eventos da ocorrência; resolver uma pendência é `POST /v1/reviews/{id}/resolve` (D-18). `rejeitar` vale em `candidate`, `confirmed` e `reopened` (E-17) e não se aplica a estas linhas.

"Cobre a área" = o ponto da ocorrência cai na faixa calibrada da câmera naquela foto. Exemplos (SINTÉTICO, ocorrência em P0, faixa 3–20 m e ±6 m): câmera em (0; −10), heading 0° → frente 10,00 m, dentro; câmera em (0; −30) → 30,00 m, fora; câmera em (8; −10) → lateral −8,00 m, fora; câmera em (0; 10) com heading 180° ou em (−10; 0) com heading 90° → dentro da faixa, mas direção diferente da observação original (não basta).

| # | Estado | Foto posterior ao evento de referência? | Cobre a área, direção ≤ 45° da original, foto `processed` sem flag de qualidade? | Detecção da classe no raio? | Resultado automático | Decisão humana possível |
|---|---|---|---|---|---|---|
| V1 | `repair_reported` | sim (após o reporte) | sim | não | Cria **candidato a verificação**: linha em `occurrence_photo_links` com `link_type = verificacao` e pendência `kind = verificacao`, para o par antes/depois | `verificar` com `evidence_photo_id` → `verified_closed`; `pedir_retorno` → `in_progress`; ou não agir e manter `repair_reported` |
| V2 | `repair_reported` | sim | sim | sim | **Revisão: reparo contestado** (regra 6) | `pedir_retorno` → `in_progress`; ou resolver a pendência sem mudar o estado (vinculando ou descartando a detecção) |
| V3 | `repair_reported` | sim | não (sem cobertura, outra direção, foto com falha ou baixa qualidade) | não | Nada. Ausência de detecção sem cobertura não é evidência | — |
| V4 | `repair_reported` | não (foto anterior, upload atrasado) | qualquer | qualquer | Vincula com `link_type = historica`, se houver detecção | — |
| V5 | `repair_reported` | sem foto posterior | — | — | Nada. `verificar` é recusado sem candidato V1 (T06) | — |
| V6 | qualquer estado anterior a `repair_reported` | — | sim | não | Nada. Não inferir reparo sem reporte | — |
| V7 | `verified_closed` | sim (após a verificação) | — | sim, candidata única | **Revisão: candidata a reabertura** (caso A-12) | `reabrir` → `reopened`, vínculo `reabertura` e nova versão; ou resolver a pendência descartando a detecção |
| V8 | `verified_closed` | não | — | sim | Vincula com `link_type = historica` (casos A-12b e A-12c) | — |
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

### 7.1 Campos que preciso do A2 e situação após o ADR-0002 (nenhum contrato foi alterado)

| Onde | Campo | Para quê | Situação |
|---|---|---|---|
| `camera_profiles` | `focal_px` ou HFOV, `cx`, `cy`, distorção; `roll`, desvio de guinada; `range_min_m`, `range_max_m`, `lateral_max_m`; `sigma_pitch_deg`, `sigma_heading_deg` | Fórmulas 1.3–1.5. "FOV/intrinsics" e "pitch" não bastam. | **Aberto**: o ADR não trata |
| `photos` / metadata | `fix_age_ms`; `heading_accuracy_deg`; `heading_source`; heading ausente como nulo, nunca 0 | Compensação do fix e hipótese 3. | **Resolvido** (D-12) |
| `detections` | `uncertainty_m` anulável; `position_method`; vocabulário fechado de `quality_flags` | Fallback e "incerteza desconhecida" (T05). | `position_method` **resolvido** (D-03); incerteza anulável e lista de `quality_flags` **abertas** |
| `occurrences` | instantes de reparo, verificação e reabertura; `position_method`; regra de atualização de `estimate_point` | Regras 6, V1–V9 e idade. | Instantes **resolvidos** por `occurrence_events`, sem colunas (D-09); `position_method` **resolvido** (D-03); atualização do ponto **aberta** |
| `occurrence_observations` | `link_type`: `observacao`, `historica`, `reabertura`; `UNIQUE (tenant_id, detection_id)` | Uma detecção, um vínculo; contagem de reincidência. | **Resolvido** (ADR, "Vínculo") |
| `occurrence_photo_links` | `tenant_id`, `occurrence_id`, `photo_id`, `link_type = verificacao`, `linked_at`, `run_id`, `model_version_id` | V1: foto posterior sem detecção. | **Resolvido** (D-07, E-13); unicidade por ocorrência e foto é proposta |
| `review_items`, `review_candidates` | `kind`, `photo_id`, `detection_id` opcional, motivo e estado; candidatas por FK composta | Regras 2 a 6, V1, V2 e V7. | **Resolvido** (D-08, E-12, E-15); **abertas** a lista de motivos e a coluna de ocorrência que sustenta a unicidade |
| ações humanas | `rejeitar` (`candidate`, `confirmed` ou `reopened` → `rejected`), `atribuir` também de `reopened`, `iniciar_atendimento` (`assigned` → `in_progress`), `pedir_retorno` (`repair_reported` → `in_progress`) | Decisões da seção 5. Total de 11 ações. | **Resolvido** (D-06, E-17) |
| `AssociationDecision` | `decision`, `occurrence_id`, `candidate_ids`, `reason_codes`, `rule_version`, `radius_m` | O R1 cita o tipo e não define os campos. | **Aberto** |
| `PriorityResult` / `PriorityFactors` | `{value, known}` por fator e `reference_at` | Seção 4. | **Resolvido** (D-04) |
| execução | como saber a execução de detecção ativa de uma foto e que ela terminou com zero detecções | V1, V3, V9. | **Aberto** |
| via | `via_ref` ou segmento, se o map matching do R1.1 for adotado | Casos A-05 e A-07. | **Aberto** |

### 7.2 Inconsistências e lacunas no R1 / R1.1

1. **Raio de 8 m × meta de localização.** Modelo ilustrativo (erro 2D isotrópico com mediana 5 m; não é medição): P90 = 9,11 m, dentro da meta, mas duas estimativas independentes do mesmo buraco ficam a até 8 m em só 58,8 % dos casos; contra um ponto exato, 83,0 %. Para 90 % seria preciso raio de 12,89 m. Cumprir a meta não garante que o raio de 8 m consolide passagens repetidas. **Aberto:** o raio virou parâmetro (D-20) e depende da bancada do T05.
2. **Gate de captura × associação.** O R1 aceita fix com precisão até 15 m e idade até 2 s (16,4 m a 8,2 m/s); o raio é 8 m. Parte das fotos aceitas não permite associação automática. **Resolvido** (D-20, E-11): o avanço trata a idade do fix, e fotos com precisão entre 8 e 15 m são aceitas de propósito, sem associação automática. A proporção será medida no T02. Nos parâmetros sintéticos, o corte ocorre antes dos 8 m de `accuracy_m`: 7,85 m com objeto a 10 m e 5,99 m a 20 m; com avanço de 16,4 m, 7,55 e 5,37 m.
3. **Fallback.** `PositionEstimate` tem lat/lon opcionais, mas o §4 manda mostrar a posição de captura como estimativa. **Resolvido** (D-03): preencher com a captura e distinguir por `position_method`.
4. **T05 fixa 7,9/8,1 m**, mas o raio só vale "após teste de localização". **Resolvido** (D-19): testes parametrizados por `r ± 0,1 m`.
5. **Janela temporal** citada no §2 (passo 6) e no §4 sem valor. **Aberto.**
6. **Via e sentido** são critérios (R1 §4, R1.1 §2) sem campo no schema. **Aberto.**
7. **"Candidato para revisão"** (§2, passo 6): não ficava claro se é ocorrência em `candidate` ou associação pendente. **Resolvido** (D-08): é pendência em `review_items`.
8. **Estados.** **Resolvido:** instantes de reparo por evento (D-09), retorno após reparo insuficiente (`pedir_retorno`, D-06) e detecção perto de `rejected` (revisão, casos A-16), saída de `reopened` por `atribuir` e rejeição de `confirmed` ou `reopened` (E-17).
9. **Prioridade.** Neutro, arredondamento, reincidência, classe/via, gravidade e relógio da idade. **Resolvido**, exceto classe/via, idade de ocorrência reaberta após `pedir_retorno` e momento do recálculo (seção 4.3).
10. **Atualização de `estimate_point`** e de `uncertainty_m` da ocorrência ao associar: não especificada. **Aberto:** o E-06 dá o privilégio ao detector, mas não a regra. Proposta: associação automática nunca sobrescreve ponto `manual`.
11. **Calibração.** R1 §8 dá "calibração T05" ao A3 e T05 ao A4; `docs/protocols/calibration.md` não tem dono claro. **Aberto.**
12. **Percentil** da meta P90 sem método definido. **Aberto.**
13. **Foto entre o reporte e a verificação.** Se uma foto com detecção, tirada depois do reporte, sobe quando a ocorrência já está `verified_closed`, a regra 6 e V8 a tratam como histórica, embora ela conteste o reparo. **Resolvido** (E-17): entra como `historica` (A-12c). O operador não recebe aviso.
14. **Incerteza nula.** A regra 3 busca com `r + uncertainty_m`, mas não define o raio quando a incerteza é nula (P-05, P-06). **Resolvido** (E-18): 20 m, só para revisão (A-18).

### 7.2.1 Lacunas do ADR-0002

**Resolvidas na seção 7 do ADR:** privilégios do detector (E-06), candidato a verificação na fila (E-12), execução e modelo no vínculo de foto (E-13), escolha da detecção na mesma foto (E-14), pendência repetida (E-15), erro de heading e dado ausente no avanço (E-16).

**Abertas:**

1. **Privilégio para atualizar pendência.** O E-15 manda atualizar a pendência existente, mas o E-06 só dá `INSERT` em `review_items` e `review_candidates`. Falta `UPDATE` nas colunas necessárias.
2. **Chave da pendência única.** `review_items` não tem coluna de ocorrência no ADR, e uma pendência pode ter várias candidatas. Sem definir a ocorrência principal, o banco não garante a unicidade.
3. **Detecções seguintes.** `review_items` guarda uma só `detection_id`. O ADR não diz onde ficam as das passagens seguintes nem as outras caixas da mesma foto. Sem isso, um buraco novo perto do antigo some dentro da pendência aberta.
4. **Nada encontrado na busca ampliada.** O E-11 diz que fotos entre 8 e 15 m "vão a revisão", e o E-18 usa a busca "só para revisão". Não dizem o que fazer sem candidata. Mantive nova ocorrência em `candidate`, com flag (A-08b, A-18b).
5. **Curva.** O avanço em linha reta erra em curva, e o E-16 não cobre esse erro.

### 7.3 Perguntas ao integrador

Numeração original mantida.

1. **Resolvida** (D-04): neutro 0,5 e meio para cima.
2. **Resolvida** (D-05): `min(n;3)/3`, por turnos distintos.
3. **Aberta.** Com duas ou mais candidatas, sempre revisão (buracos vizinhos irão para revisão em toda passagem), ou admitir regra de dominância depois da bancada?
4. **Resolvida** (D-08): pendência em `review_items`, sem ocorrência.
5. **Resolvida** (ADR-0002, "Rejeitadas"): vai a revisão, com uma pendência aberta por ocorrência e tipo (E-15).
6. **Aberta.** Via/sentido: aceitar o corredor de captura (3,5 m) como sinal provisório, ou esperar `via_ref`?
7. **Aberta.** Janela temporal e `r_mov` do entulho: quais valores iniciais?
8. **Aberta.** Quem é dono do protocolo de calibração, A3 ou A4?
9. **Aberta.** Os scripts de verificação devem entrar no repositório em T05 como teste, ou continuar fora?
10. **Resolvida** (D-20): compensação adotada e limite de 2 s mantido.
11. **Resolvida** (E-14): duas caixas da mesma foto, sem ocorrência prévia, criam duas ocorrências.
12. **Resolvida** (E-17): após `pedir_retorno`, a idade conta desde `first_seen_at` (S-19).
13. **Resolvida** (E-15): a regra das rejeitadas vale só para a mesma classe.
14. **Nova.** Se a ocorrência já foi reaberta e recebe `pedir_retorno`, a idade conta desde `first_seen_at` (texto do E-17) ou desde a reabertura (D-05)?
15. **Nova.** `reparo_contestado` (V2) usa `kind = verificacao`, como proposto, ou `associacao`?
16. **Nova.** As lacunas abertas em 7.2.1, itens 1 a 4.
