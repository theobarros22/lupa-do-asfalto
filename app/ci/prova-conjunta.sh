#!/usr/bin/env bash
# App contra um servidor de verdade. Uso: prova-conjunta.sh http://10.0.2.2:PORTA CODIGO_DE_CADASTRO
# APKs debug e androidTest já instalados. Apaga os dados do app no emulador.
set -euo pipefail
cd "$(dirname "$0")"
source comum.sh
servidor=$1
codigo=$2

adb shell pm clear "$APP"
adb logcat -c
trap com_rede EXIT
com_rede
passo 'ProvaConjunta#passo1_cadastrar' -e servidor "$servidor" -e codigo "$codigo"
matar
sem_rede
passo 'ProvaConjunta#passo2_capturarOffline' -e servidor "$servidor"
matar
com_rede
passo 'ProvaConjunta#passo3_sincronizar' -e servidor "$servidor"
matar
passo 'ProvaConjunta#passo4_ressincronizar' -e servidor "$servidor"
adb logcat -d -s PROVA:I
