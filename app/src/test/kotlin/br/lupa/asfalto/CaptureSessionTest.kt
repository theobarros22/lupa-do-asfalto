package br.lupa.asfalto

import br.lupa.asfalto.capture.CaptureSession
import br.lupa.asfalto.capture.Discard
import br.lupa.asfalto.capture.Fix
import br.lupa.asfalto.capture.ImageSource
import br.lupa.asfalto.capture.Shot
import br.lupa.asfalto.capture.withinLimits
import br.lupa.asfalto.sync.DiscardCounts
import java.io.IOException
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** O gate junto com quem o chama, com relógio, câmera e gravação injetados. */
class CaptureSessionTest {
    private var clock = NOW
    private var exposureDelayMs = 100L
    private var room = true
    private var cameraFails = false
    private var saveFails = false
    private var qualityOk = true
    private val saved = mutableListOf<Pair<Fix, Int>>()
    private var persisted = DiscardCounts()

    private val session = CaptureSession(
        images = object : ImageSource {
            override suspend fun capture(): Shot {
                if (cameraFails) throw IllegalStateException("câmera ocupada")
                clock += exposureDelayMs * 1_000_000
                return Shot(byteArrayOf(1), 1920, 1080, 0, clock)
            }
        },
        hasRoom = { room },
        save = { _, fix, ageMs ->
            if (saveFails) throw IOException("disco cheio")
            saved += fix to ageMs
        },
        saveCounts = { persisted = it },
        initial = DiscardCounts(),
        now = { clock },
        acceptable = { qualityOk },
    )

    private fun at(lat: Double = -23.5505, accuracyM: Double? = 6.2, ageMs: Long = 500) =
        fix(lat = lat, accuracyM = accuracyM, ageMs = ageMs, nowNanos = clock)

    /** Um segundo do turno, com os fixes que chegaram nele. */
    private fun second(vararg fixes: Fix) = runBlocking {
        fixes.forEach(session::onFix)
        session.tick()
        clock += 1_000_000_000
    }

    @Test fun dg16_failedCaptureDoesNotMoveTheReference() {
        second(at())
        saveFails = true
        second(at(lat = N21))
        assertEquals(DiscardCounts(semEspaco = 1), persisted)
        saveFails = false
        second(at(lat = N30))
        assertEquals(2, saved.size)
    }

    @Test fun dg17_savedCaptureMovesTheReference() {
        second(at())
        second(at(lat = N21))
        second(at(lat = N30))
        assertEquals(2, saved.size)
        assertEquals(DiscardCounts(), persisted)
    }

    @Test fun dg22_fixThatAgesUntilExposureIsDiscarded() {
        second(at())
        exposureDelayMs = 200
        second(at(lat = N21, ageMs = 1_900))
        assertEquals(1, saved.size)
        assertEquals(DiscardCounts(fixVelho = 1), persisted)
        exposureDelayMs = 100
        second(at(lat = N21))
        assertEquals("a referência continuou na origem", 2, saved.size)
    }

    @Test fun dg23_exactlyTwoSecondsAtExposureIsAccepted() {
        second(at(ageMs = 1_900))
        assertEquals(2_000, saved.single().second)
    }

    @Test fun f12_withoutAnyFixSinceTheStartCountsSemFix() {
        repeat(5) { second() }
        assertEquals(DiscardCounts(semFix = 5), persisted)
    }

    @Test fun f12_lostSignalCountsFixVelhoAndRecentFixIsNotEvaluatedAgain() {
        second(at(accuracyM = 30.0, ageMs = 0)) // avaliado em 0 s
        second() // 1 s: ainda vale
        second() // 2 s: ainda vale
        assertEquals(DiscardCounts(precisaoBaixa = 1), persisted)
        second() // 3 s
        second() // 4 s
        assertEquals(DiscardCounts(precisaoBaixa = 1, fixVelho = 2), persisted)
    }

    @Test fun f12_invalidFixDoesNotCountAsHavingAFix() {
        second(at(accuracyM = null))
        second()
        assertEquals(DiscardCounts(fixInvalido = 1, semFix = 1), persisted)
    }

    @Test fun dg25_oneEvaluationPerSecond() {
        second(*Array(5) { at(accuracyM = 30.0) })
        assertEquals(DiscardCounts(precisaoBaixa = 1), persisted)
    }

    @Test fun e07_withoutRoomCapturePausesWarnsAndResumes() {
        room = false
        second(at())
        second(at())
        assertEquals(Discard.SEM_ESPACO, session.alert)
        assertEquals(DiscardCounts(semEspaco = 2), persisted)
        assertTrue(saved.isEmpty())
        room = true
        second(at())
        assertNull(session.alert)
        assertEquals(1, saved.size)
    }

    @Test fun e08_cameraFailureIsCountedAndCaptureComesBack() {
        cameraFails = true
        second(at())
        assertEquals(Discard.CAMERA_INDISPONIVEL, session.alert)
        assertEquals(DiscardCounts(cameraIndisponivel = 1), persisted)
        cameraFails = false
        second(at())
        assertEquals(1, saved.size)
    }

    @Test fun e23_refusedQualityDoesNotEnterTheQueueNorMoveTheReference() {
        second(at())
        qualityOk = false
        second(at(lat = N21))
        assertEquals(DiscardCounts(qualidadeImagem = 1), persisted)
        qualityOk = true
        second(at(lat = N30))
        assertEquals(2, saved.size)
    }

    @Test fun defaultQualityOnlyEnforcesTheContractLimits() {
        fun shot(bytes: Int, width: Int, height: Int) = Shot(ByteArray(bytes), width, height, 0, 0)
        assertTrue(withinLimits(shot(5 * 1024 * 1024, 4000, 3000)))
        assertFalse(withinLimits(shot(5 * 1024 * 1024 + 1, 1920, 1080)))
        assertFalse(withinLimits(shot(1, 4000, 3001)))
        assertFalse(withinLimits(shot(0, 1920, 1080)))
    }
}
