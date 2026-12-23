package br.lupa.asfalto.sync

import java.time.DateTimeException
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.util.concurrent.TimeUnit
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.contentOrNull

/** O que fazer com o item, conforme o ADR-0003 J-03. */
sealed interface Reply {
    data class Ok(val status: Int, val body: JsonObject) : Reply

    /** Definitivo para o item: fica retido, com o motivo, e não segura os demais. */
    data class Final(val reason: String) : Reply

    data class Retry(val reason: String, val afterMs: Long? = null) : Reply

    /** Exige novo cadastro. */
    data class Blocked(val code: String) : Reply
}

fun JsonObject.text(key: String) = (get(key) as? JsonPrimitive)?.contentOrNull

/** Tudo menos 401, que a [Api] resolve renovando o token. */
fun classify(status: Int, body: JsonObject?, retryAfter: String?, nowMs: Long): Reply {
    val code = body?.text("code")
    return when {
        status in 200..299 && body != null -> Reply.Ok(status, body)
        status == 413 -> Reply.Final("413 ${code ?: "payload_too_large"}")
        // Sem o código do contrato, quem respondeu não foi a API (endereço errado, proxy): não condena o item.
        status in setOf(404, 409, 422) && code != null -> Reply.Final("$status $code")
        else -> Reply.Retry("HTTP $status", parseRetryAfter(retryAfter, nowMs))
    }
}

/** Segundos ou data HTTP, no máximo um dia. */
fun parseRetryAfter(value: String?, nowMs: Long): Long? {
    val text = value?.trim() ?: return null
    val ms = text.toLongOrNull()?.let { TimeUnit.SECONDS.toMillis(it) } ?: try {
        ZonedDateTime.parse(text, DateTimeFormatter.RFC_1123_DATE_TIME).toInstant().toEpochMilli() - nowMs
    } catch (_: DateTimeException) {
        return null
    }
    return ms.coerceIn(0, MAX_WAIT_MS)
}

val MAX_WAIT_MS = TimeUnit.DAYS.toMillis(1)
