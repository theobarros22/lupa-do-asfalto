#!/usr/bin/env bash
# Captura sem conexão, processo morto por force-stop e envio quando a rede volta. APKs já instalados.
set -euo pipefail
cd "$(dirname "$0")"
source comum.sh

adb shell pm clear "$APP"
adb logcat -c
sem_rede
trap com_rede EXIT

passo 'ProcessoMorto#passo1_capturaSemConexaoEEsperaMorrer' >/tmp/passo1.txt 2>&1 &
for _ in $(seq 120); do
  adb logcat -d -s PROVA:I | grep -q 'passo1 pronto' && break
  sleep 1
done
adb logcat -d -s PROVA:I | grep 'passo1 pronto' || { cat /tmp/passo1.txt; exit 1; }
pid=$(adb shell pidof "$APP")
echo "vivo: pid=$pid"
matar
wait || true
echo "morto por force-stop. Arquivos no aparelho, com o app parado:"
esperado=$(sha256sum ../../docs/protocols/fixtures/captura-sintetica.jpg | cut -d' ' -f1)
adb shell "run-as $APP sh -c 'sha256sum files/spool/*.jpg'" | tee /tmp/spool.txt
[ "$(grep -c "$esperado" /tmp/spool.txt)" = 2 ]

passo 'ProcessoMorto#passo2_reabreEnviaQuandoAConexaoVolta'
adb logcat -d -s PROVA:I
