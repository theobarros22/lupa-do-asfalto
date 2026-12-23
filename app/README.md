# App de captura (Android)

Captura foto e posição durante o turno, guarda em fila durável e envia em rede não tarifada. Prova técnica, só com dados sintéticos: câmera em rua, aparelho em rota e publicação em loja seguem bloqueados (ADR-0003 J-12).

Exige Android 14 (API 34) ou superior. As regras vêm de `docs/adr/`, do contrato em `docs/protocols/openapi.yaml` e da matriz do A1 em `docs/protocols/t00/`.

## Compilar e testar

Precisa de JDK 21 e SDK Android com a plataforma 37. Na pasta `app/`:

```sh
./gradlew testDebugUnitTest lintDebug assembleDebug   # sem aparelho
ci/emulador.sh                                        # emulador ligado: instrumentados, processo morto e roteiro conjunto
```

As fixtures são lidas de `docs/protocols/fixtures/`, sem cópia. O esquema do banco fica em `schemas/`; mudança nas tabelas exige nova versão, migração e teste.

`ci/sabotagem.py` estraga nove pontos, um por vez, e exige que o teste indicado falhe. No CI, roda em commit com `[sabotagem]` na mensagem.

## Prova do processo morto

`ci/processo-morto.sh` desliga a rede do emulador, captura, mata o app com `am force-stop`, confere os arquivos com o app parado, reabre, religa o Wi-Fi e compara o que o servidor falso recebeu.

## Prova conjunta com o servidor real

Fora do conjunto padrão. Precisa de um emulador com a API na máquina hospedeira e de um código de cadastro **com perfil de câmera**, válido por 15 minutos.

```sh
./gradlew installDebug installDebugAndroidTest
ci/prova-conjunta.sh http://10.0.2.2:PORTA CODIGO
```

O roteiro apaga os dados do app e mata o processo entre os passos. Equivale a:

```sh
R=br.lupa.asfalto.test/androidx.test.runner.AndroidJUnitRunner
C=br.lupa.asfalto.ProvaConjunta
adb shell pm clear br.lupa.asfalto
adb shell am instrument -w -e class $C#passo1_cadastrar -e servidor URL -e codigo CODIGO $R
adb shell am force-stop br.lupa.asfalto; adb shell svc wifi disable; adb shell svc data disable
adb shell am instrument -w -e class $C#passo2_capturarOffline -e servidor URL $R
adb shell am force-stop br.lupa.asfalto; adb shell svc wifi enable; adb shell svc data enable
adb shell am instrument -w -e class $C#passo3_sincronizar -e servidor URL $R
adb shell am force-stop br.lupa.asfalto
adb shell am instrument -w -e class $C#passo4_ressincronizar -e servidor URL $R
adb logcat -d -s PROVA:I
```

| Passo | Confere |
| --- | --- |
| 1 | Cadastro por código e perfil de câmera |
| 2 | Sem rede: turno, duas fotos na fila e encerramento |
| 3 | A fila sobreviveu ao processo. Primeira foto: 202. Segunda: 202 gravado, resposta descartada no app, JPEG mantido |
| 4 | Mesmo `photo_id` e bytes: 200 com `duplicate: true`, e só então o JPEG some |

As duas fotos usam os bytes e a posição da captura comum, com IDs novos e horário atual. `PROVA` no logcat traz `photo_id`, `shift_id` e `sha256` para conferir no banco e no storage.

## O que fica no aparelho

- JPEG e banco no armazenamento interno do app, fora de backup e de troca de aparelho. A chave do dispositivo fica cifrada pelo Android Keystore; o token, só na memória.
- Foto só é apagada depois da confirmação do servidor. Exceção: aparelho revogado, 7 dias depois de saber da revogação (ADR-0002 E-05, prazo a confirmar).
- Item recusado (404, 409, 413, 422) fica retido, com o motivo na tela, e ocupa espaço do teto de 8 GB.
