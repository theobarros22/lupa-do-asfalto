package br.lupa.asfalto.capture

import kotlin.math.asin
import kotlin.math.cos
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt

/** Fix de posição. [elapsedNanos] é o instante no relógio monotônico; [gpsAtMs], o do GNSS. */
data class Fix(
    val lat: Double,
    val lon: Double,
    val accuracyM: Double?,
    val speedMps: Double?,
    val elapsedNanos: Long,
    val gpsAtMs: Long = 0,
    val headingDeg: Double? = null,
    val headingAccuracyDeg: Double? = null,
)

/** Lista fechada de motivos de descarte (ADR-0002 D-11 e E-09). */
enum class Discard {
    SEM_FIX, FIX_INVALIDO, FIX_VELHO, PRECISAO_BAIXA, VELOCIDADE_BAIXA, QUALIDADE_IMAGEM, SEM_ESPACO, CAMERA_INDISPONIVEL,
}

sealed interface Decision {
    data class Capture(val firstOfShift: Boolean) : Decision

    /** Distância ainda não percorrida: não é descarte e não é contada. */
    data object Wait : Decision

    data class Drop(val reason: Discard) : Decision
}

data class GateConfig(
    val minDistanceM: Double = 20.0,
    val minSpeedMps: Double = 5.0 / 3.6,
    val maxAccuracyM: Double = 15.0,
    val maxAgeNanos: Long = 2_000_000_000,
)

/** Regra da matriz do A1, §3.2. A ordem importa: a distância vem antes da velocidade. */
class DistanceGate(val config: GateConfig = GateConfig()) {
    fun evaluate(received: Fix?, lastCapture: Fix?, nowNanos: Long): Decision {
        if (received == null) return Decision.Drop(Discard.SEM_FIX)
        if (!isValid(received)) return Decision.Drop(Discard.FIX_INVALIDO)
        if (isOld(received, nowNanos)) return Decision.Drop(Discard.FIX_VELHO)
        if (received.accuracyM!! > config.maxAccuracyM) return Decision.Drop(Discard.PRECISAO_BAIXA)
        if (lastCapture != null && !farEnough(haversineM(lastCapture, received))) return Decision.Wait
        if (received.speedMps!! < config.minSpeedMps) return Decision.Drop(Discard.VELOCIDADE_BAIXA)
        return Decision.Capture(firstOfShift = lastCapture == null)
    }

    fun isValid(fix: Fix) = fix.lat in -90.0..90.0 && fix.lon in -180.0..180.0 &&
        fix.accuracyM.isMeasure() && fix.speedMps.isMeasure()

    fun isOld(fix: Fix, nowNanos: Long) = nowNanos - fix.elapsedNanos !in 0..config.maxAgeNanos

    /** Sem tolerância (ADR-0002 D-19). */
    fun farEnough(distanceM: Double) = distanceM >= config.minDistanceM

    private fun Double?.isMeasure() = this != null && isFinite() && this >= 0
}

private const val EARTH_RADIUS_M = 6_371_008.8

fun haversineM(a: Fix, b: Fix): Double {
    val lat1 = Math.toRadians(a.lat)
    val lat2 = Math.toRadians(b.lat)
    val h = sin((lat2 - lat1) / 2).pow(2) +
        cos(lat1) * cos(lat2) * sin(Math.toRadians(b.lon - a.lon) / 2).pow(2)
    return 2 * EARTH_RADIUS_M * asin(sqrt(h))
}
