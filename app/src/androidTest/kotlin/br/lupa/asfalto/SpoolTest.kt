package br.lupa.asfalto

import br.lupa.asfalto.capture.Discard
import br.lupa.asfalto.storage.Recovered
import br.lupa.asfalto.storage.SendState
import br.lupa.asfalto.storage.sha256
import br.lupa.asfalto.sync.CaptureMetadata
import br.lupa.asfalto.sync.SyncResult
import br.lupa.asfalto.sync.contractJson
import java.io.File
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

class SpoolTest {
    private val rig = Rig()

    @After fun close() = rig.close()

    private val fixtureMetadata =
        contractJson.decodeFromJsonElement(CaptureMetadata.serializer(), Fixture.metadata)

    @Test fun savesFinalBytesAndExactMetadata() = runBlocking {
        val id = capture(rig.spool, rig.dao, rig.openShift())
        val photo = rig.dao.photo(id)!!
        assertEquals(Fixture.metadata, Json.parseToJsonElement(photo.metadataJson))
        assertEquals(Fixture.sha256, photo.sha256)
        assertEquals(SendState.pending, photo.state)
        assertEquals(Fixture.jpeg.size.toLong(), photo.bytes)
        assertArrayEquals(Fixture.jpeg, rig.spool.file(id).readBytes())
        assertEquals("sem temporário nem metadado solto", setOf("$id.jpg"), rig.files())
        assertEquals(1, rig.dao.shift(Fixture.shiftId)!!.nextSeq)
    }

    @Test fun deathBetweenFileAndQueueIsRecoveredWithTheSameId() = runBlocking {
        rig.openShift()
        rig.spool.persistFiles(fixtureMetadata, Fixture.jpeg)
        assertNull(rig.dao.photo(Fixture.photoId))

        assertEquals(Recovered(registered = 1), rig.newSpool().recover())

        val photo = rig.dao.photo(Fixture.photoId)!!
        assertEquals(Fixture.metadata, Json.parseToJsonElement(photo.metadataJson))
        assertEquals(Fixture.sha256, photo.sha256)
        assertEquals("a sequência não se repete", 1, rig.dao.shift(Fixture.shiftId)!!.nextSeq)
        assertEquals(setOf("${Fixture.photoId}.jpg"), rig.files())
        assertEquals(Recovered(), rig.newSpool().recover())
    }

    @Test fun orphanWithoutTrustworthyMetadataIsDiscardedAndCounted() = runBlocking {
        rig.openShift()
        File(rig.dir, "sem-metadados.jpg").writeBytes(Fixture.jpeg)
        rig.spool.persistFiles(fixtureMetadata, byteArrayOf(1, 2, 3)) // digest não bate
        File(rig.dir, "x.jpg.tmp").writeBytes(byteArrayOf(1))
        assertEquals(Recovered(discarded = 2), rig.newSpool().recover())
        assertEquals(emptySet<String>(), rig.files())
        assertNull(rig.dao.photo(Fixture.photoId))
    }

    @Test fun interruptedUploadGoesBackToTheQueueWithTheSameId() = runBlocking {
        val id = capture(rig.spool, rig.dao, rig.openShift())
        rig.dao.startUpload(id)
        assertEquals(SendState.uploading, rig.dao.photo(id)!!.state)
        rig.newSpool().recover()
        assertEquals(SendState.pending, rig.dao.photo(id)!!.state)
        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertEquals(setOf(Fixture.photoId), rig.server.stored.keys)
    }

    @Test fun deathBetweenAckAndDeleteOnlyFinishesTheCleanup() = runBlocking {
        val id = capture(rig.spool, rig.dao, rig.openShift())
        rig.dao.acknowledge(id, rig.nowMs)
        rig.newSpool().recover()
        assertFalse(rig.spool.file(id).exists())
        assertEquals(SendState.acked, rig.dao.photo(id)!!.state)
    }

    @Test fun rowWithoutFileBecomesAVisibleError() = runBlocking {
        val id = capture(rig.spool, rig.dao, rig.openShift())
        rig.spool.file(id).delete()
        rig.newSpool().recover()
        assertEquals("arquivo_ausente", rig.dao.rejections().single().error)
    }

    @Test fun spoolCapPausesCaptureAndDeletesNothing() = runBlocking {
        Rig(capBytes = 5L * 1024 * 1024 + 2 * Fixture.jpeg.size - 1).use { small ->
            val shift = small.openShift()
            val ids = List(2) { capture(small.spool, small.dao, shift) }
            assertFalse(small.spool.hasRoom())
            try {
                capture(small.spool, small.dao, shift)
                fail("deveria pausar")
            } catch (_: IllegalStateException) {
                // captura descartada
            }
            assertEquals(1, small.dao.shift(shift.shiftId)!!.discards.semEspaco)
            assertTrue(ids.all { small.spool.file(it).exists() })
            assertEquals(2, small.dao.queued())

            assertEquals(SyncResult.DONE, small.syncer.run())
            assertTrue("a confirmação libera o espaço", small.spool.hasRoom())
        }
    }

    @Test fun writeFailureQueuesNothing() = runBlocking {
        val shift = rig.openShift()
        rig.dir.deleteRecursively()
        try {
            capture(rig.spool, rig.dao, shift)
            fail("deveria falhar")
        } catch (e: IllegalStateException) {
            assertTrue(e.message!!.contains("semEspaco=1"))
        }
        assertEquals(0, rig.dao.queued())
        assertEquals(0, rig.dao.shift(shift.shiftId)!!.nextSeq)
    }

    @Test fun interruptedShiftIsContinuedWithItsCounters() = runBlocking {
        val first = rig.openShift()
        rig.dao.saveDiscards(br.lupa.asfalto.storage.ShiftDiscards(first.shiftId, first.discards.plus(Discard.SEM_FIX)))
        val again = rig.newSpool().openShift("front-fixed-v1", "0.1.0")
        assertEquals(first.shiftId, again.shiftId)
        assertEquals(1, again.discards.semFix)
        rig.spool.endShift()
        assertNull(rig.dao.openShift())
        assertNotNull(rig.dao.shift(first.shiftId)!!.endedAt)
    }

    @Test fun digestIsTheOneOfTheCommonFixture() = assertEquals(Fixture.sha256, sha256(Fixture.jpeg))
}
