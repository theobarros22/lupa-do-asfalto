package br.lupa.asfalto

import android.content.Context
import androidx.room.Room
import androidx.test.platform.app.InstrumentationRegistry
import br.lupa.asfalto.capture.CaptureSession
import br.lupa.asfalto.capture.Fix
import br.lupa.asfalto.capture.ImageSource
import br.lupa.asfalto.capture.Shot
import br.lupa.asfalto.storage.Enrollment
import br.lupa.asfalto.storage.QueueDao
import br.lupa.asfalto.storage.QueueDb
import br.lupa.asfalto.storage.Shift
import br.lupa.asfalto.storage.ShiftDiscards
import br.lupa.asfalto.storage.Spool
import br.lupa.asfalto.storage.sha256
import br.lupa.asfalto.sync.Api
import br.lupa.asfalto.sync.DiscardCounts
import br.lupa.asfalto.sync.Syncer
import br.lupa.asfalto.sync.contractJson
import br.lupa.asfalto.sync.httpClient
import br.lupa.asfalto.sync.text
import java.io.File
import java.time.Instant
import java.util.UUID
import java.util.concurrent.TimeUnit
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import mockwebserver3.Dispatcher
import mockwebserver3.MockResponse
import mockwebserver3.MockWebServer
import mockwebserver3.RecordedRequest
import mockwebserver3.SocketEffect
import okhttp3.MultipartReader
import okio.Buffer
import org.junit.Assert.assertEquals

val instrumentation get() = InstrumentationRegistry.getInstrumentation()
val app get() = instrumentation.targetContext.applicationContext as App

fun shell(command: String): String = instrumentation.uiAutomation.executeShellCommand(command).use {
    java.io.FileInputStream(it.fileDescriptor).readBytes().decodeToString()
}

fun waitUntil(what: String, seconds: Int = 60, condition: () -> Boolean) {
    val limit = System.nanoTime() + TimeUnit.SECONDS.toNanos(seconds.toLong())
    while (!condition()) {
        check(System.nanoTime() < limit) { "não aconteceu em $seconds s: $what" }
        Thread.sleep(200)
    }
}

/** A captura comum de docs/protocols/fixtures, lida como asset do APK de teste. */
object Fixture {
    private fun asset(name: String) = instrumentation.context.assets.open(name).use { it.readBytes() }

    val json = Json.parseToJsonElement(asset("captura-sintetica.json").decodeToString()).jsonObject
    val jpeg = asset(json.text("image_file")!!)
    val metadata = json.getValue("metadata").jsonObject
    val shift = json.getValue("shift").jsonObject
    val close = json.getValue("close").jsonObject
    val discards = contractJson.decodeFromJsonElement(DiscardCounts.serializer(), close.getValue("discard_counts"))
    val photoId = metadata.text("photo_id")!!
    val shiftId = shift.text("shift_id")!!
    val sha256 = metadata.getValue("image").jsonObject.text("sha256")!!
    private val position = metadata.getValue("position").jsonObject
    private val image = metadata.getValue("image").jsonObject

    private fun JsonObject.number(key: String) = getValue(key).jsonPrimitive.content.toDouble()

    fun ms(utc: String) = Instant.parse(utc).toEpochMilli()

    fun fix(elapsedNanos: Long, lat: Double = position.number("lat"), gpsAtMs: Long = ms(metadata.text("gps_at")!!)) = Fix(
        lat = lat,
        lon = position.number("lon"),
        accuracyM = position.number("accuracy_m"),
        speedMps = metadata.number("speed_mps"),
        elapsedNanos = elapsedNanos,
        gpsAtMs = gpsAtMs,
        headingDeg = metadata.number("heading_deg"),
        headingAccuracyDeg = metadata.number("heading_accuracy_deg"),
    )

    fun shot(elapsedNanos: Long, capturedAtMs: Long = ms(metadata.text("captured_at")!!), bytes: ByteArray = jpeg) =
        Shot(bytes, image.number("width").toInt(), image.number("height").toInt(), capturedAtMs, elapsedNanos)

    /** Primeiro turno e primeira foto com os IDs da captura comum; os seguintes, aleatórios. */
    fun ids(): () -> String {
        val known = ArrayDeque(listOf(shiftId, photoId))
        return { known.removeFirstOrNull() ?: UUID.randomUUID().toString() }
    }
}

/** Passa pelo gate e pela gravação de verdade; só câmera, posição e relógio são sintéticos. */
suspend fun capture(
    spool: Spool,
    dao: QueueDao,
    shift: Shift,
    lat: Double = -23.5505,
    gpsAtMs: Long? = null,
    capturedAtMs: Long? = null,
    bytes: ByteArray = Fixture.jpeg,
): String {
    val clock = 1_000_000_000_000L
    var id: String? = null
    val session = CaptureSession(
        images = object : ImageSource {
            override suspend fun capture() =
                if (capturedAtMs == null) {
                    Fixture.shot(clock + 123_000_000, bytes = bytes)
                } else {
                    Fixture.shot(clock + 123_000_000, capturedAtMs, bytes)
                }
        },
        hasRoom = spool::hasRoom,
        save = { shot, fix, ageMs -> id = spool.save(shift.shiftId, shot, fix, ageMs) },
        saveCounts = { dao.saveDiscards(ShiftDiscards(shift.shiftId, it)) },
        initial = shift.discards,
        now = { clock },
    )
    session.onFix(if (gpsAtMs == null) Fixture.fix(clock, lat) else Fixture.fix(clock, lat, gpsAtMs))
    session.tick()
    return checkNotNull(id) { "captura descartada: ${session.counts}" }
}

const val DEVICE_KEY = "chave-sintetica-0123456789"

/** App inteiro fora da tela, com banco em memória, pasta e preferências próprias. */
class Rig(val server: FakeServer = FakeServer(), capBytes: Long = Long.MAX_VALUE / 2) : AutoCloseable {
    private val context: Context = instrumentation.targetContext
    private val name = "teste-${UUID.randomUUID()}"
    private val db = Room.inMemoryDatabaseBuilder(context, QueueDb::class.java).build()
    var nowMs = Fixture.ms(Fixture.shift.text("started_at")!!)
    val dir = File(context.cacheDir, name)
    val dao = db.dao()
    val spool = newSpool(capBytes)
    val enrollment = Enrollment(context.getSharedPreferences(name, Context.MODE_PRIVATE))
        .apply { save(server.url, "dev_sintetico", DEVICE_KEY, "front-fixed-v1") }

    // Tempo curto só para o caso em que o servidor grava e não responde.
    val api = Api(enrollment, httpClient().newBuilder().readTimeout(2, TimeUnit.SECONDS).build())
    val syncer = Syncer(dao, spool, enrollment, api) { nowMs }

    fun newSpool(capBytes: Long = Long.MAX_VALUE / 2) =
        Spool(dir, dao, capBytes, minFreeBytes = 0, newId = Fixture.ids(), nowMs = { nowMs })

    suspend fun openShift() = spool.openShift("front-fixed-v1", "0.1.0")

    fun files() = dir.list()!!.toSet()

    override fun close() {
        db.close()
        server.close()
        dir.deleteRecursively()
        context.deleteSharedPreferences(name)
    }
}

/** Servidor falso com a semântica de fotos do ADR-0003 J-05 e uma fila de respostas programadas. */
class FakeServer(port: Int = 0) : AutoCloseable {
    class Upload(val metadata: String, val image: ByteArray, val bearer: String?)

    val log = mutableListOf<String>()
    val shifts = mutableListOf<JsonObject>()
    val closes = mutableListOf<JsonObject>()
    val uploads = mutableListOf<Upload>()
    val stored = mutableMapOf<String, String>()
    val photoReplies = mutableListOf<Int>()

    /** Respostas para os próximos envios de foto, na ordem. */
    val nextPhoto = ArrayDeque<Scripted>()
    var shiftReply: MockResponse? = null
    var tokenReply: MockResponse? = null
    var validToken = "token-1"
    private var issued = 0

    class Scripted(val store: Boolean, val response: MockResponse)

    private val server = MockWebServer().apply {
        dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) = synchronized(this@FakeServer) { answer(request) }
        }
        start(port)
    }
    val url = "http://localhost:${server.port}"

    private fun answer(request: RecordedRequest): MockResponse {
        val path = request.url.encodedPath
        log += path
        val body = request.body!!
        if (path == "/v1/device/token") return tokenReply ?: issueToken(Json.parseToJsonElement(body.utf8()).jsonObject)
        val bearer = request.headers["Authorization"]
        if (path == "/v1/photos") {
            val upload = parse(request)
            uploads += upload.copyWith(bearer)
            if (bearer != "Bearer $validToken") return error(401, "token_expired")
            val scripted = nextPhoto.removeFirstOrNull() ?: return store(upload)
            if (scripted.store) store(upload)
            return scripted.response
        }
        if (bearer != "Bearer $validToken") return error(401, "token_expired")
        shiftReply?.let { return it }
        val json = Json.parseToJsonElement(body.utf8()).jsonObject
        val closing = path.endsWith("/close")
        (if (closing) closes else shifts) += json
        val id = if (closing) path.split("/")[3] else json.text("shift_id")
        return reply(if (closing) 200 else 201, """{"shift_id":"$id","state":"open","started_at":"x","ended_at":null}""")
    }

    private fun Upload.copyWith(bearer: String?) = Upload(metadata, image, bearer)

    private fun issueToken(request: JsonObject): MockResponse {
        assertEquals(setOf("device_public_id", "device_key"), request.keys)
        if (request.text("device_key") != DEVICE_KEY) return error(401, "credential_invalid")
        validToken = "token-${++issued}"
        return reply(200, """{"access_token":"$validToken","token_type":"Bearer","expires_in":900}""")
    }

    private fun parse(request: RecordedRequest): Upload {
        val boundary = request.headers["Content-Type"]!!.substringAfter("multipart/form-data; boundary=")
        val parts = mutableMapOf<String, ByteArray>()
        MultipartReader(Buffer().write(request.body!!), boundary).use { reader ->
            while (true) {
                val part = reader.nextPart() ?: break
                val name = part.headers["Content-Disposition"]!!.substringAfter("name=\"").substringBefore('"')
                assertEquals(if (name == "image") "image/jpeg" else "application/json", part.headers["Content-Type"])
                parts[name] = part.body.readByteArray()
            }
        }
        assertEquals(setOf("metadata", "image"), parts.keys)
        return Upload(parts.getValue("metadata").decodeToString(), parts.getValue("image"), null)
    }

    private fun store(upload: Upload): MockResponse {
        val metadata = Json.parseToJsonElement(upload.metadata).jsonObject
        val id = metadata.text("photo_id")!!
        val digest = sha256(upload.image)
        assertEquals(metadata.getValue("image").jsonObject.text("sha256"), digest)
        val previous = stored.putIfAbsent(id, digest)
        val status = if (previous == null) 202 else if (previous == digest) 200 else 409
        photoReplies += status
        return if (status == 409) error(409, "photo_digest_conflict") else ack(status, id, duplicate = status == 200)
    }

    override fun close() = server.close()

    companion object {
        fun reply(status: Int, body: String) =
            MockResponse.Builder().code(status).addHeader("Content-Type", "application/json").body(body).build()

        fun error(status: Int, code: String, retryAfter: String? = null): MockResponse {
            val body = buildJsonObject {
                put("code", code)
                put("message", "sintético")
                put("request_id", "req-sintetico")
            }
            val response = reply(status, body.toString())
            return if (retryAfter == null) response else response.newBuilder().addHeader("Retry-After", retryAfter).build()
        }

        fun ack(status: Int, id: String, duplicate: Boolean) =
            reply(status, """{"photo_id":"$id","processing_state":"received","duplicate":$duplicate}""")

        /** Grava e não responde: o cliente só vê o tempo esgotar. */
        fun storeAndLoseReply() =
            Scripted(store = true, MockResponse.Builder().onResponseStart(SocketEffect.Stall).build())
    }
}
