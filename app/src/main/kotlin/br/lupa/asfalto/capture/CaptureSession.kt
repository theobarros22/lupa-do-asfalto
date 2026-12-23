package br.lupa.asfalto.capture

import android.database.SQLException
import br.lupa.asfalto.sync.DiscardCounts
import java.io.IOException
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.withContext

/** JPEG final e o instante da exposição, nos dois relógios. */
class Shot(val jpeg: ByteArray, val width: Int, val height: Int, val capturedAtMs: Long, val elapsedNanos: Long)

interface ImageSource {
    suspend fun capture(): Shot
}

interface PositionSource {
    fun start(onFix: (Fix) -> Unit)
    fun stop()
}

/** Limites iniciais do contrato. O critério de nitidez depende da bancada e ainda não existe. */
const val MAX_JPEG_BYTES = 5L * 1024 * 1024
private const val MAX_PIXELS = 12_000_000L

fun withinLimits(shot: Shot) =
    shot.jpeg.isNotEmpty() && shot.jpeg.size <= MAX_JPEG_BYTES && shot.width.toLong() * shot.height <= MAX_PIXELS

/**
 * Turno em captura. [tick] é chamado uma vez por segundo e soma no máximo um motivo de descarte.
 * A referência de distância só avança quando a foto foi persistida.
 */
class CaptureSession(
    private val images: ImageSource,
    private val hasRoom: suspend () -> Boolean,
    private val save: suspend (Shot, Fix, fixAgeMs: Int) -> Unit,
    private val saveCounts: suspend (DiscardCounts) -> Unit,
    initial: DiscardCounts,
    private val now: () -> Long,
    private val acceptable: (Shot) -> Boolean = ::withinLimits,
    private val gate: DistanceGate = DistanceGate(),
) {
    @Volatile private var incoming: Fix? = null

    @Volatile var lastFix: Fix? = null
        private set

    /** Problema que pede atenção do operador: sem espaço ou câmera indisponível. */
    @Volatile var alert: Discard? = null
        private set

    var counts = initial
        private set
    private var lastCapture: Fix? = null

    fun onFix(fix: Fix) {
        incoming = fix
    }

    suspend fun tick() {
        val fresh = incoming
        incoming = null
        val previous = lastFix
        // Fix já avaliado e ainda recente: não há avaliação nova a fazer.
        if (fresh == null && previous != null && !gate.isOld(previous, now())) return
        if (fresh != null && gate.isValid(fresh)) lastFix = fresh

        // Sem fix novo, o último válido já passou de 2 s e conta fix_velho; sem nenhum, sem_fix (ADR F-12).
        val fix = fresh ?: previous
        when (val decision = gate.evaluate(fix, lastCapture, now())) {
            Decision.Wait -> alert = null
            is Decision.Drop -> discard(decision.reason)
            is Decision.Capture -> when (val failure = capture(fix!!)) {
                null -> {
                    lastCapture = fix
                    alert = null
                }
                else -> discard(failure)
            }
        }
    }

    private suspend fun capture(fix: Fix): Discard? {
        if (!hasRoom()) return Discard.SEM_ESPACO
        val shot = try {
            images.capture()
        } catch (e: CancellationException) {
            throw e
        } catch (_: Exception) {
            return Discard.CAMERA_INDISPONIVEL
        }
        if (gate.isOld(fix, shot.elapsedNanos)) return Discard.FIX_VELHO
        if (!acceptable(shot)) return Discard.QUALIDADE_IMAGEM
        return try {
            // Encerrar o turno não pode cortar a gravação ao meio.
            withContext(NonCancellable) { save(shot, fix, ((shot.elapsedNanos - fix.elapsedNanos) / 1_000_000).toInt()) }
            null
        } catch (_: IOException) {
            Discard.SEM_ESPACO
        } catch (_: SQLException) {
            Discard.SEM_ESPACO
        }
    }

    private suspend fun discard(reason: Discard) {
        alert = reason.takeIf { it == Discard.SEM_ESPACO || it == Discard.CAMERA_INDISPONIVEL }
        counts = counts.plus(reason)
        try {
            saveCounts(counts)
        } catch (_: SQLException) {
            // Disco cheio: o total fica na memória e vai na próxima gravação.
        }
    }
}
