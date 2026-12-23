package br.lupa.asfalto

import android.util.Log
import androidx.test.platform.app.InstrumentationRegistry
import br.lupa.asfalto.storage.SendState
import br.lupa.asfalto.storage.validServerUrl
import br.lupa.asfalto.sync.Api
import br.lupa.asfalto.sync.Reply
import br.lupa.asfalto.sync.SyncResult
import br.lupa.asfalto.sync.Syncer
import br.lupa.asfalto.sync.httpClient
import java.io.IOException
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.Interceptor
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeNotNull
import org.junit.Before
import org.junit.Test

/**
 * App contra o servidor real, em passos separados: ver README.md. Só roda com `-e servidor URL`.
 * Usa os bytes e a posição da captura comum, com IDs novos e horário atual, para poder ser repetida e não
 * depender da tolerância de relógio do servidor (ADR-0003 J-09).
 */
class ProvaConjunta {
    private val arguments = InstrumentationRegistry.getArguments()
    private val dao = app.db.dao()

    @Before fun onlyWithServer() {
        assumeNotNull(arguments.getString("servidor"))
        runBlocking { app.ready.await() }
    }

    private fun say(text: String) {
        Log.i("PROVA", text)
    }

    /** Guarda o status e o `duplicate` de cada foto; [lose] descarta a resposta depois de o servidor gravar. */
    private class Replies(private val lose: Int? = null) : Interceptor {
        val photos = mutableListOf<Pair<Int, Boolean?>>()

        override fun intercept(chain: Interceptor.Chain): okhttp3.Response {
            val response = chain.proceed(chain.request())
            if (chain.request().url.encodedPath != "/v1/photos") return response
            val body = Json.parseToJsonElement(response.peekBody(65_536).string()).jsonObject
            photos += response.code to body["duplicate"]?.jsonPrimitive?.boolean
            if (photos.size == lose) {
                response.close()
                throw IOException("resposta perdida de propósito")
            }
            return response
        }
    }

    private fun sync(replies: Replies): SyncResult = runBlocking {
        val api = Api(app.enrollment, httpClient().newBuilder().addInterceptor(replies).build())
        val syncer = Syncer(dao, app.spool, app.enrollment, api)
        syncer.run().also { say("resultado=$it respostas=${replies.photos} problema=${syncer.problem}") }
    }

    @Test fun passo1_cadastrar() = runBlocking {
        val server = checkNotNull(validServerUrl(arguments.getString("servidor")!!, BuildConfig.DEBUG))
        val code = checkNotNull(arguments.getString("codigo")) { "falta -e codigo" }
        val reply = app.api.enroll(server, code)
        assertTrue("cadastro: ${(reply as? Reply.Final)?.reason ?: (reply as? Reply.Retry)?.reason}", reply is Reply.Ok)
        checkNotNull(app.enrollment.cameraProfile) { "o código precisa ter perfil de câmera" }
        say("cadastrado ${app.enrollment.publicId}")
    }

    @Test fun passo2_capturarOffline() = runBlocking {
        val shift = app.spool.openShift(app.enrollment.cameraProfile!!, BuildConfig.VERSION_NAME)
        val now = System.currentTimeMillis()
        for (lat in listOf(-23.5505, -23.5503111)) {
            val id = capture(app.spool, dao, shift, lat, gpsAtMs = now, capturedAtMs = now + 123)
            assertEquals(SendState.pending, dao.photo(id)!!.state)
            say("capturada photo_id=$id shift_id=${shift.shiftId} sha256=${Fixture.sha256}")
        }
        app.spool.endShift()
    }

    /** A primeira foto é confirmada; a segunda é gravada no servidor, mas a resposta se perde. */
    @Test fun passo3_sincronizar() = runBlocking {
        val queued = dao.pendingPhotos()
        assertEquals("a fila sobreviveu ao processo", 2, queued.size)
        for (photo in queued) assertArrayEquals(Fixture.jpeg, app.spool.file(photo.photoId).readBytes())

        val replies = Replies(lose = 2)
        assertEquals(SyncResult.RETRY, sync(replies))

        assertEquals(listOf<Pair<Int, Boolean?>>(202 to false, 202 to false), replies.photos)
        val left = dao.pendingPhotos().single()
        assertTrue("sem confirmação, o JPEG fica", app.spool.file(left.photoId).exists())
    }

    /** Mesmo photo_id e mesmos bytes: o servidor responde duplicata e só então o JPEG some. */
    @Test fun passo4_ressincronizar() = runBlocking {
        val left = dao.pendingPhotos().single()

        val replies = Replies()
        assertEquals(SyncResult.DONE, sync(replies))

        assertEquals(listOf<Pair<Int, Boolean?>>(200 to true), replies.photos)
        assertEquals(SendState.acked, dao.photo(left.photoId)!!.state)
        assertFalse(app.spool.file(left.photoId).exists())
        assertTrue("turno registrado e encerrado", dao.shiftsToSync().isEmpty())
        assertEquals(emptyList<Any>(), dao.rejections())
    }
}
