"""Estraga um ponto por vez e exige que o teste indicado falhe. Precisa de emulador ligado; restaura os arquivos."""

import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

APP = Path(__file__).parents[1]
SRC = APP / "src/main/kotlin/br/lupa/asfalto"
# nome, arquivo, trecho original, trecho estragado, teste (sem # = JVM)
CASES = [
    ("apagar antes da confirmação", "sync/Syncer.kt", "dao.startUpload(id)",
     "dao.startUpload(id); spool.file(id).delete()",
     "SyncTest#lostReplyRepeatsTheSamePhotoAndOnlyDeletesAfterTheDuplicateAck"),
    ("photo_id novo a cada tentativa", "sync/Syncer.kt", "api.uploadPhoto(photo.metadataJson, jpeg)",
     "api.uploadPhoto(photo.metadataJson.replace(id, java.util.UUID.randomUUID().toString()), jpeg)",
     "SyncTest#lostReplyRepeatsTheSamePhotoAndOnlyDeletesAfterTheDuplicateAck"),
    ("aceitar confirmação de outra foto", "sync/Syncer.kt", "|| !body.text(key).equals(id, ignoreCase = true)", "",
     "SyncTest#successWithoutTheSameIdConfirmsNothing"),
    ("ignorar o Retry-After", "sync/Syncer.kt", "in 1..MAX_WAIT_MS", "in 1..0L",
     "SyncTest#unavailableRespectsRetryAfter"),
    ("esquecer o arquivo órfão", "storage/Spool.kt", "adopt(jpeg) ->", "false && adopt(jpeg) ->",
     "SpoolTest#deathBetweenFileAndQueueIsRecoveredWithTheSameId"),
    ("não devolver uploading à fila", "storage/Spool.kt", "        dao.requeueInterrupted()\n", "",
     "SpoolTest#interruptedUploadGoesBackToTheQueueWithTheSameId"),
    ("409 repetível", "sync/Reply.kt", "setOf(404, 409, 422)", "setOf(404, 422)", "ReplyTest"),
    ("tolerância no gate", "capture/DistanceGate.kt", "distanceM >= config.minDistanceM",
     "distanceM >= config.minDistanceM - 0.05", "DistanceGateTest"),
    ("não conferir a idade na exposição", "capture/CaptureSession.kt",
     "if (gate.isOld(fix, shot.elapsedNanos)) return Discard.FIX_VELHO", "", "CaptureSessionTest"),
]  # fmt: skip


def failures(folder: Path) -> int:
    reports = [ElementTree.parse(p).getroot() for p in folder.rglob("TEST-*.xml")]  # noqa: S314 - gerado pelo build
    return sum(len(r.findall(".//failure")) + len(r.findall(".//error")) for r in reports)


missed = []
for name, file, good, bad, test in CASES:
    path = SRC / file
    original = path.read_text(encoding="utf-8")
    if original.count(good) != 1:
        sys.exit(f"trecho não encontrado uma única vez: {name}")
    if "#" in test:
        folder = APP / "build/outputs/androidTest-results"
        argument = f"-Pandroid.testInstrumentationRunnerArguments.class=br.lupa.asfalto.{test}"
        command = ["connectedDebugAndroidTest", argument]
    else:
        folder = APP / "build/test-results"
        command = ["testDebugUnitTest", "--tests", f"br.lupa.asfalto.{test}"]
    subprocess.run(["rm", "-rf", str(folder)], check=True)  # noqa: S603, S607
    try:
        path.write_text(original.replace(good, bad), encoding="utf-8")
        run = subprocess.run(["./gradlew", "-q", *command], cwd=APP, capture_output=True, text=True)  # noqa: S603
        # Erro de compilação não conta: o teste precisa ter rodado e falhado.
        caught = run.returncode != 0 and failures(folder) > 0
    finally:
        path.write_text(original, encoding="utf-8")
    print(f"{'PEGA' if caught else 'ESCAPOU'}: {name} -> {test}", flush=True)
    if not caught:
        missed.append(name)
        print(run.stdout[-1500:], run.stderr[-3000:], flush=True)
sys.exit(1 if missed else 0)
