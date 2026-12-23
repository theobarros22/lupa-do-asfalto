package br.lupa.asfalto

import android.content.Intent
import android.util.Log
import androidx.work.WorkInfo
import androidx.work.WorkManager
import br.lupa.asfalto.storage.SendState
import br.lupa.asfalto.storage.ShiftDiscards
import br.lupa.asfalto.storage.Spool
import br.lupa.asfalto.sync.CaptureMetadata
import br.lupa.asfalto.sync.SyncWorker
import br.lupa.asfalto.sync.contractJson
import br.lupa.asfalto.sync.text
import br.lupa.asfalto.ui.MainActivity
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

private const val PORT = 18080
private const val ORPHAN_ID = "ef57df70-5a2c-467f-a5a0-34aba0488e7b"

/**
 * Prova em dois processos, orquestrada por ci/processo-morto.sh: o primeiro passo não termina, é morto por
 * `am force-stop`. Banco, pasta, preferências e WorkManager são os do app.
 */
class ProcessoMorto {
    private val dao = app.db.dao()
    private val work = WorkManager.getInstance(app)

    private fun workState() = work.getWorkInfosForUniqueWork(SyncWorker.NAME).get().map { it.state }

    @Test fun passo1_capturaSemConexaoEEsperaMorrer(): Unit = runBlocking {
        app.ready.await()
        app.enrollment.save("http://localhost:$PORT", "dev_sintetico", DEVICE_KEY, "front-fixed-v1")
        var nowMs = Fixture.ms(Fixture.shift.text("started_at")!!)
        val spool = Spool(app.spoolDir, dao, newId = Fixture.ids(), nowMs = { nowMs })
        val shift = spool.openShift("front-fixed-v1", "0.1.0")
        assertEquals(Fixture.photoId, capture(spool, dao, shift))
        dao.saveDiscards(ShiftDiscards(shift.shiftId, Fixture.discards))
        nowMs = Fixture.ms(Fixture.close.text("ended_at")!!)
        spool.endShift()
        // Segunda foto: arquivo salvo, mas o processo morre antes de registrar a fila.
        val orphan = contractJson.decodeFromJsonElement(CaptureMetadata.serializer(), Fixture.metadata)
            .copy(photoId = ORPHAN_ID, seq = 1)
        spool.persistFiles(orphan, Fixture.jpeg)

        SyncWorker.enqueue(app)
        TimeUnit.SECONDS.sleep(5)
        assertEquals("sem rede, o trabalho espera", listOf(WorkInfo.State.ENQUEUED), workState())
        assertEquals(SendState.pending, dao.photo(Fixture.photoId)!!.state)

        Log.i("PROVA", "passo1 pronto para morrer pid=${android.os.Process.myPid()}")
        TimeUnit.MINUTES.sleep(10)
        error("o processo deveria ter sido morto")
    }

    @Test fun passo2_reabreEnviaQuandoAConexaoVolta() {
        Log.i("PROVA", "passo2 pid=${android.os.Process.myPid()}")
        FakeServer(PORT).use { server ->
            val intent = Intent(app, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            instrumentation.startActivitySync(intent)
            runBlocking {
                assertEquals(1, app.ready.await().registered)
                for (id in listOf(Fixture.photoId, ORPHAN_ID)) {
                    val photo = dao.photo(id)!!
                    assertEquals(SendState.pending, photo.state)
                    assertEquals(Fixture.sha256, photo.sha256)
                    assertArrayEquals(Fixture.jpeg, app.spool.file(id).readBytes())
                }
            }
            TimeUnit.SECONDS.sleep(5)
            assertTrue("ainda sem rede, nada sai", server.log.isEmpty())

            shell("svc wifi enable")
            waitUntil("as duas fotos confirmadas", 240) { runBlocking { dao.queued() } == 0 }

            assertEquals(Fixture.shift, server.shifts.single())
            assertEquals(Fixture.close, server.closes.single())
            assertEquals(2, server.uploads.size)
            val sent = server.uploads.associateBy {
                contractJson.decodeFromString<CaptureMetadata>(it.metadata).photoId
            }
            assertEquals(Fixture.metadata, Json.parseToJsonElement(sent.getValue(Fixture.photoId).metadata))
            assertTrue(ORPHAN_ID in sent)
            for (upload in server.uploads) assertArrayEquals(Fixture.jpeg, upload.image)
            for (id in sent.keys) assertFalse(app.spool.file(id).exists())
        }
    }
}
