package br.lupa.asfalto.sync

import br.lupa.asfalto.storage.Enrollment
import java.io.IOException
import java.util.concurrent.TimeUnit
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import okhttp3.Call
import okhttp3.Callback
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response

private val JSON = "application/json".toMediaType()
private val JPEG = "image/jpeg".toMediaType()
private const val MAX_REPLY_BYTES = 64L * 1024

/** Sem redirecionamento: credencial e foto só vão ao endereço cadastrado. Sem registro de requisição em log. */
fun httpClient(): OkHttpClient = OkHttpClient.Builder()
    .followRedirects(false)
    .connectTimeout(15, TimeUnit.SECONDS)
    .readTimeout(60, TimeUnit.SECONDS)
    .writeTimeout(60, TimeUnit.SECONDS)
    .callTimeout(5, TimeUnit.MINUTES)
    .build()

class Api(private val enrollment: Enrollment, private val client: OkHttpClient = httpClient()) {
    /** Só na memória. */
    @Volatile private var token: String? = null

    private class Http(val status: Int, val body: JsonObject?, val retryAfter: String?) {
        fun reply() = classify(status, body, retryAfter, System.currentTimeMillis())
    }

    /** Troca o código de uso único pela identidade do aparelho. */
    suspend fun enroll(serverUrl: String, code: String): Reply = guarded {
        val http = send(serverUrl, "/v1/device/enroll", json(EnrollRequest(code)))
        val publicId = http.body?.text("device_public_id")
        val key = http.body?.text("device_key")
        when {
            http.status == 401 -> Reply.Final(http.body?.text("code") ?: "401")
            http.status == 201 && publicId != null && key != null -> {
                enrollment.save(serverUrl, publicId, key, http.body.text("camera_profile"))
                token = null
                http.reply()
            }
            else -> http.reply()
        }
    }

    suspend fun createShift(request: ShiftCreateRequest) = authorized("/v1/shifts", json(request))

    suspend fun closeShift(shiftId: String, request: ShiftCloseRequest) =
        authorized("/v1/shifts/$shiftId/close", json(request))

    suspend fun uploadPhoto(metadataJson: String, jpeg: ByteArray) = authorized(
        "/v1/photos",
        MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("metadata", null, metadataJson.encodeToByteArray().toRequestBody(JSON))
            .addFormDataPart("image", "image.jpg", jpeg.toRequestBody(JPEG))
            .build(),
    )

    private suspend fun authorized(path: String, body: RequestBody): Reply = guarded {
        val server = enrollment.serverUrl ?: return@guarded Reply.Blocked("credential_invalid")
        if (token == null) renew(server)?.let { return@guarded it }
        var http = send(server, path, body, token)
        if (http.status == 401 && http.body?.text("code") in setOf("token_expired", "credential_invalid")) {
            // Uma renovação só. Quem decide que a credencial não vale mais é a rota de token.
            token = null
            renew(server)?.let { return@guarded it }
            http = send(server, path, body, token)
        }
        if (http.status == 401) unauthorized(http) else http.reply()
    }

    /** Nulo quando o token foi renovado. */
    private suspend fun renew(server: String): Reply? {
        val publicId = enrollment.publicId
        val key = enrollment.deviceKey()
        if (publicId == null || key == null) return Reply.Blocked("credential_invalid")
        val http = send(server, "/v1/device/token", json(TokenRequest(publicId, key)))
        token = http.body?.text("access_token").takeIf { http.status == 200 }
        if (token != null) return null
        if (http.status == 401) return unauthorized(http)
        // Recusa da renovação não diz nada sobre o item: nunca é definitiva para ele.
        return http.reply() as? Reply.Retry ?: Reply.Retry("token: HTTP ${http.status}")
    }

    private fun unauthorized(http: Http): Reply = when (val code = http.body?.text("code")) {
        "device_revoked", "credential_invalid" -> Reply.Blocked(code)
        else -> Reply.Retry("HTTP 401")
    }

    private inline fun <reified T> json(value: T) =
        contractJson.encodeToString(value).encodeToByteArray().toRequestBody(JSON)

    private suspend fun send(server: String, path: String, body: RequestBody, bearer: String? = null): Http {
        val request = Request.Builder().url(server + path).post(body)
        if (bearer != null) request.header("Authorization", "Bearer $bearer")
        return client.newCall(request.build()).await()
    }

    private suspend fun Call.await(): Http = suspendCancellableCoroutine { continuation ->
        continuation.invokeOnCancellation { cancel() }
        enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) = continuation.resumeWithException(e)

            override fun onResponse(call: Call, response: Response) = continuation.resumeWith(
                runCatching {
                    response.use {
                        val text = it.peekBody(MAX_REPLY_BYTES).string()
                        val body = runCatching { Json.parseToJsonElement(text) as? JsonObject }.getOrNull()
                        Http(it.code, body, it.header("Retry-After"))
                    }
                },
            )
        })
    }

    private suspend fun guarded(block: suspend () -> Reply): Reply = try {
        block()
    } catch (e: IOException) {
        Reply.Retry("rede: ${e.javaClass.simpleName}")
    }
}
