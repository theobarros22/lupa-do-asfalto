package br.lupa.asfalto

import br.lupa.asfalto.capture.Decision
import br.lupa.asfalto.capture.Decision.Capture
import br.lupa.asfalto.capture.Decision.Drop
import br.lupa.asfalto.capture.Decision.Wait
import br.lupa.asfalto.capture.Discard.FIX_INVALIDO
import br.lupa.asfalto.capture.Discard.FIX_VELHO
import br.lupa.asfalto.capture.Discard.PRECISAO_BAIXA
import br.lupa.asfalto.capture.Discard.SEM_FIX
import br.lupa.asfalto.capture.Discard.VELOCIDADE_BAIXA
import br.lupa.asfalto.capture.DistanceGate
import br.lupa.asfalto.capture.Fix
import br.lupa.asfalto.capture.haversineM
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Pontos sintéticos da matriz do A1, §3.3. */
const val NOW = 100_000_000_000L

fun fix(
    lat: Double = -23.5505,
    lon: Double = -46.6333,
    accuracyM: Double? = 6.2,
    speedMps: Double? = 8.2,
    ageMs: Long = 500,
    nowNanos: Long = NOW,
) = Fix(lat, lon, accuracyM, speedMps, nowNanos - ageMs * 1_000_000)

val ORIGIN = fix()
const val N19 = -23.5503291
const val E19 = -46.6331136
const val N19_8 = -23.5503219
const val E19_8 = -46.6331058
const val N20_2 = -23.5503183
const val E20_2 = -46.6331018
const val N21 = -23.5503111
const val N30 = -23.5502302

/** Casos DG do gate puro. Os que dependem de quem o chama estão em CaptureSessionTest. */
class DistanceGateTest {
    private val gate = DistanceGate()
    private val distanceOk = Capture(firstOfShift = false)

    private fun check(expected: Decision, fix: Fix?, last: Fix? = ORIGIN) =
        assertEquals(expected, gate.evaluate(fix, last, NOW))

    @Test fun dg01_firstFixCaptures() = check(Capture(firstOfShift = true), ORIGIN, last = null)

    @Test fun dg02_samePointWaits() = check(Wait, ORIGIN)

    @Test fun dg03_dg04_nineteenMetersWait() {
        check(Wait, fix(lat = N19))
        check(Wait, fix(lon = E19))
    }

    @Test fun dg05_dg06_twentyPointTwoCaptures() {
        check(distanceOk, fix(lat = N20_2))
        check(distanceOk, fix(lon = E20_2))
    }

    @Test fun dg07_twentyOneCaptures() = check(distanceOk, fix(lat = N21))

    @Test fun dg08_dg09_ageLimitIsInclusive() {
        check(Drop(FIX_VELHO), fix(lat = N21, ageMs = 2_001))
        check(distanceOk, fix(lat = N21, ageMs = 2_000))
    }

    @Test fun fixFromTheFutureIsOld() = check(Drop(FIX_VELHO), fix(lat = N21, ageMs = -1))

    @Test fun dg10_dg11_accuracyLimitIsInclusive() {
        check(Drop(PRECISAO_BAIXA), fix(lat = N21, accuracyM = 15.1))
        check(distanceOk, fix(lat = N21, accuracyM = 15.0))
    }

    @Test fun dg12_dg13_speed() {
        check(Drop(VELOCIDADE_BAIXA), fix(lat = N21, speedMps = 1.38))
        check(distanceOk, fix(lat = N21, speedMps = 1.39))
    }

    @Test fun dg14_ageComesBeforeAccuracy() = check(Drop(FIX_VELHO), fix(lat = N21, ageMs = 3_000, accuracyM = 30.0))

    @Test fun dg15_notFiniteMissingNegativeOrOutOfRangeIsInvalid() {
        val bad = listOf(
            fix(accuracyM = Double.NaN), fix(accuracyM = Double.POSITIVE_INFINITY), fix(accuracyM = null),
            fix(accuracyM = -1.0), fix(speedMps = Double.NaN), fix(speedMps = null), fix(speedMps = -0.1),
            fix(lat = Double.NaN), fix(lon = Double.NaN), fix(lat = 90.1), fix(lat = -90.1), fix(lon = 180.1),
            fix(lon = Double.NEGATIVE_INFINITY),
        )
        for (item in bad) {
            check(Drop(FIX_INVALIDO), item)
            check(Drop(FIX_INVALIDO), item, last = null)
        }
    }

    @Test fun dg18_nineteenPointEightWaits() {
        check(Wait, fix(lat = N19_8))
        check(Wait, fix(lon = E19_8))
    }

    @Test fun dg19_speedLimitIsInclusive() = check(distanceOk, fix(lat = N21, speedMps = 5.0 / 3.6))

    @Test fun dg20_distanceHasNoTolerance() {
        assertTrue(gate.farEnough(20.0))
        assertFalse(gate.farEnough(Math.nextDown(20.0)))
    }

    @Test fun dg21_distanceComesBeforeSpeed() = check(Wait, fix(lat = N19, speedMps = 0.0))

    @Test fun stoppedFirstFixIsSlow() = check(Drop(VELOCIDADE_BAIXA), fix(speedMps = 0.0), last = null)

    @Test fun dg24_noFix() = check(Drop(SEM_FIX), null)

    @Test fun haversineMatchesTheMatrix() {
        val expected = mapOf(
            fix(lat = N19) to 19.0032, fix(lon = E19) to 19.0004, fix(lat = N19_8) to 19.8038,
            fix(lon = E19_8) to 19.7955, fix(lat = N20_2) to 20.2041, fix(lon = E20_2) to 20.2032,
            fix(lat = N21) to 21.0048, fix(lat = N30) to 30.0004,
        )
        for ((point, meters) in expected) assertEquals(meters, haversineM(ORIGIN, point), 0.001)
    }
}
