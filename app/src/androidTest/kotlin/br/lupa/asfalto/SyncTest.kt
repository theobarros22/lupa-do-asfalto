package br.lupa.asfalto

import br.lupa.asfalto.FakeServer.Scripted
import br.lupa.asfalto.storage.SendState
import br.lupa.asfalto.storage.ShiftDiscards
import br.lupa.asfalto.sync.RETENTION_AFTER_REVOCATION_MS
import br.lupa.asfalto.sync.SyncResult
import br.lupa.asfalto.sync.text
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Envio contra servidor falso, com a captura comum (ADR-0003 J-01 a J-05). */
class SyncTest {
    private val rig = Rig()
    private val server = rig.server

    @After fun close() = rig.close()

    private fun assertIsFixture(upload: FakeServer.Upload) {
        assertEquals(Fixture.metadata, Json.parseToJsonElement(upload.metadata))
        assertArrayEquals(Fixture.jpeg, upload.image)
    }

    @Test fun sendsExactlyTheCaptureInOrderAndOnlyThenDeletes() = runBlocking {
        val shift = rig.openShift()
        capture(rig.spool, rig.dao, shift)
        rig.dao.saveDiscards(ShiftDiscards(shift.shiftId, Fixture.discards))
        rig.nowMs = Fixture.ms(Fixture.close.text("ended_at")!!)
        rig.spool.endShift()
        assertTrue(rig.spool.file(Fixture.photoId).exists())

        assertEquals(SyncResult.DONE, rig.syncer.run())

        assertEquals(
            listOf("/v1/device/token", "/v1/shifts", "/v1/shifts/${Fixture.shiftId}/close", "/v1/photos"),
            server.log,
        )
        assertEquals(Fixture.shift, server.shifts.single())
        assertEquals(Fixture.close, server.closes.single())
        assertIsFixture(server.uploads.single())
        assertEquals(listOf(202), server.photoReplies)
        assertEquals(SendState.acked, rig.dao.photo(Fixture.photoId)!!.state)
        assertEquals(emptySet<String>(), rig.files())

        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertEquals("nada a repetir", 4, server.log.size)
    }

    @Test fun lostReplyRepeatsTheSamePhotoAndOnlyDeletesAfterTheDuplicateAck() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        server.nextPhoto += FakeServer.storeAndLoseReply()

        assertEquals(SyncResult.RETRY, rig.syncer.run())
        assertEquals("o servidor gravou", setOf(Fixture.photoId), server.stored.keys)
        assertEquals(SendState.pending, rig.dao.photo(Fixture.photoId)!!.state)
        assertArrayEquals("sem confirmação, o JPEG fica", Fixture.jpeg, rig.spool.file(Fixture.photoId).readBytes())

        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertEquals(listOf(202, 200), server.photoReplies)
        assertEquals(2, server.uploads.size)
        server.uploads.forEach(::assertIsFixture)
        assertEquals(server.uploads[0].metadata, server.uploads[1].metadata)
        assertEquals(1, server.stored.size)
        assertEquals(SendState.acked, rig.dao.photo(Fixture.photoId)!!.state)
        assertFalse(rig.spool.file(Fixture.photoId).exists())
    }

    @Test fun unavailableRespectsRetryAfter() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        server.nextPhoto += Scripted(store = false, FakeServer.error(503, "unavailable", retryAfter = "120"))

        assertEquals(SyncResult.RETRY, rig.syncer.run())
        assertEquals("HTTP 503", rig.syncer.problem)
        assertEquals(SendState.pending, rig.dao.photo(Fixture.photoId)!!.state)

        val before = server.log.size
        rig.nowMs += 119_000
        assertEquals(SyncResult.RETRY, rig.syncer.run())
        assertEquals("nenhuma requisição antes do prazo", before, server.log.size)

        rig.nowMs += 1_000
        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertEquals(2, server.uploads.size)
        server.uploads.forEach(::assertIsFixture)
    }

    @Test fun finalItemsAreKeptWithTheReasonAndDoNotBlockTheOthers() = runBlocking {
        val shift = rig.openShift()
        val ids = List(5) { capture(rig.spool, rig.dao, shift) }
        val refusals = listOf(
            409 to "photo_digest_conflict", 422 to "invalid_image", 404 to "not_found", 413 to "payload_too_large",
        )
        for ((status, code) in refusals) server.nextPhoto += Scripted(store = false, FakeServer.error(status, code))

        assertEquals(SyncResult.DONE, rig.syncer.run())

        refusals.zip(ids).forEach { (refusal, id) ->
            val photo = rig.dao.photo(id)!!
            assertEquals(SendState.rejected, photo.state)
            assertEquals("${refusal.first} ${refusal.second}", photo.error)
            assertTrue("retido", rig.spool.file(id).exists())
        }
        assertEquals(SendState.acked, rig.dao.photo(ids.last())!!.state)
        assertEquals(4, rig.dao.rejections().sumOf { it.n })
        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertEquals("definitivo não repete", 5, server.uploads.size)
    }

    @Test fun repeatedFailureGoesToTheEndOfTheQueue() = runBlocking {
        val shift = rig.openShift()
        val ids = List(2) { capture(rig.spool, rig.dao, shift) }
        server.nextPhoto += Scripted(store = false, FakeServer.error(500, "unavailable"))
        assertEquals(SyncResult.RETRY, rig.syncer.run())
        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertEquals(listOf(ids[1], ids[0]), server.stored.keys.toList())
    }

    @Test fun expiredTokenIsRenewedOnceAndTheSameBytesAreSent() = runBlocking {
        val shift = rig.openShift()
        capture(rig.spool, rig.dao, shift)
        assertEquals(SyncResult.DONE, rig.syncer.run())
        val second = capture(rig.spool, rig.dao, shift)
        server.log.clear()
        server.uploads.clear()
        server.validToken = "outro"

        assertEquals(SyncResult.DONE, rig.syncer.run())

        assertEquals(listOf("/v1/photos", "/v1/device/token", "/v1/photos"), server.log)
        assertEquals(server.uploads[0].metadata, server.uploads[1].metadata)
        assertArrayEquals(server.uploads[0].image, server.uploads[1].image)
        assertEquals(SendState.acked, rig.dao.photo(second)!!.state)
        assertNull(rig.enrollment.blocked)
    }

    @Test fun revokedDeviceStopsKeepsThePhotosAndPurgesThemOnlyAfterTheDeadline() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        server.nextPhoto += Scripted(store = false, FakeServer.error(401, "device_revoked"))

        assertEquals(SyncResult.BLOCKED, rig.syncer.run())
        assertEquals("device_revoked", rig.enrollment.blocked)
        assertNull("a chave não serve mais", rig.enrollment.deviceKey())
        val requests = server.log.size
        assertEquals(SyncResult.BLOCKED, rig.syncer.run())
        assertEquals("sem laço", requests, server.log.size)

        rig.nowMs += RETENTION_AFTER_REVOCATION_MS - 1
        rig.spool.recover()
        assertTrue(rig.spool.file(Fixture.photoId).exists())
        rig.nowMs += 1
        rig.spool.recover()
        assertFalse(rig.spool.file(Fixture.photoId).exists())
        assertEquals("apagada_por_revogacao", rig.dao.photo(Fixture.photoId)!!.error)
    }

    @Test fun invalidCredentialAtRenewalAsksForEnrollmentAndDeletesNothing() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        server.tokenReply = FakeServer.error(401, "credential_invalid")

        assertEquals(SyncResult.BLOCKED, rig.syncer.run())

        assertEquals("credential_invalid", rig.enrollment.blocked)
        assertEquals(listOf("/v1/device/token"), server.log)
        assertEquals(SendState.pending, rig.dao.photo(Fixture.photoId)!!.state)
        rig.nowMs += 2 * RETENTION_AFTER_REVOCATION_MS
        rig.spool.recover()
        assertTrue(rig.spool.file(Fixture.photoId).exists())
    }

    @Test fun tokenRouteUnavailableOnlyWaits() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        server.tokenReply = FakeServer.error(503, "unavailable", retryAfter = "5")
        assertEquals(SyncResult.RETRY, rig.syncer.run())
        assertNull(rig.enrollment.blocked)
        server.tokenReply = null
        rig.nowMs += 5_000
        assertEquals(SyncResult.DONE, rig.syncer.run())
    }

    @Test fun successWithoutTheSameIdConfirmsNothing() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        val wrong = listOf(
            FakeServer.ack(202, "00000000-0000-4000-8000-000000000000", duplicate = false),
            FakeServer.ack(201, Fixture.photoId, duplicate = false),
            FakeServer.reply(200, "<html>Wi-Fi da garagem</html>"),
        )
        for (response in wrong) {
            server.nextPhoto += Scripted(store = false, response)
            assertEquals(SyncResult.RETRY, rig.syncer.run())
            assertEquals(SendState.pending, rig.dao.photo(Fixture.photoId)!!.state)
            assertTrue(rig.spool.file(Fixture.photoId).exists())
        }
    }

    @Test fun refusedShiftKeepsItsPhotosWithoutSendingThem() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        server.shiftReply = FakeServer.error(409, "shift_conflict")
        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertEquals("turno_recusado", rig.dao.photo(Fixture.photoId)!!.error)
        assertTrue(rig.spool.file(Fixture.photoId).exists())
        assertTrue(server.uploads.isEmpty())
    }

    @Test fun corruptedFileIsNotSent() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        rig.spool.file(Fixture.photoId).appendBytes(byteArrayOf(0))
        assertEquals(SyncResult.DONE, rig.syncer.run())
        assertTrue(server.uploads.isEmpty())
        assertEquals("arquivo_corrompido", rig.dao.photo(Fixture.photoId)!!.error)
        assertTrue(rig.spool.file(Fixture.photoId).exists())
    }

    @Test fun offlineOnlyWaits() = runBlocking {
        capture(rig.spool, rig.dao, rig.openShift())
        server.close()
        assertEquals(SyncResult.RETRY, rig.syncer.run())
        assertEquals(SendState.pending, rig.dao.photo(Fixture.photoId)!!.state)
    }
}
