#!/usr/bin/env bash
# Tudo o que precisa de emulador, na ordem do CI.
set -euo pipefail
cd "$(dirname "$0")/.."
trap 'timeout 20 adb logcat -d -t 400 "*:W"' ERR
./gradlew --console=plain connectedDebugAndroidTest
./gradlew --console=plain installDebug installDebugAndroidTest
ci/processo-morto.sh

python3 ci/servidor_falso.py 8099 &
servidor=$!
trap 'kill $servidor' EXIT
ci/prova-conjunta.sh http://10.0.2.2:8099 codigo-sintetico
