# Funções dos roteiros que rodam no emulador. Uso: source comum.sh
APP=br.lupa.asfalto

# passo CLASSE#METODO [argumentos do am instrument]: falha se o teste não rodar e passar.
passo() {
  local saida
  saida=$(adb shell am instrument -w -r -e class "$APP.$1" "${@:2}" "$APP.test/androidx.test.runner.AndroidJUnitRunner")
  # 1 = começou, 0 = passou; pulado e falha têm código negativo.
  if [ "$(grep -o 'INSTRUMENTATION_STATUS_CODE: .*' <<<"$saida" | tr -cd '01\n-' | paste -sd,)" = 1,0 ]; then
    echo "PASSOU $1"
  else
    echo "FALHOU $1"
    echo "$saida"
    return 1
  fi
}

# O processo morre de verdade: confere que o PID existia e deixou de existir.
matar() {
  adb shell am force-stop "$APP"
  for _ in $(seq 20); do
    [ -z "$(adb shell pidof "$APP" || true)" ] && return 0
    sleep 0.5
  done
  echo "o processo continua vivo" >&2
  return 1
}

sem_rede() {
  adb shell svc wifi disable
  adb shell svc data disable
  esperar_rede none
}

com_rede() {
  adb shell svc wifi enable
  adb shell svc data enable
  esperar_rede '[0-9]'
}

esperar_rede() {
  for _ in $(seq 60); do
    adb shell dumpsys connectivity | grep -q "Active default network: $1" && return 0
    sleep 1
  done
  echo "a rede não chegou ao estado esperado: $1" >&2
  return 1
}
