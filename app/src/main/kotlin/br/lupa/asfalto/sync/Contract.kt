@file:OptIn(ExperimentalSerializationApi::class)

package br.lupa.asfalto.sync

import br.lupa.asfalto.capture.Discard
import java.time.Instant
import java.time.OffsetDateTime
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonNamingStrategy

/** Corpos enviados, conforme docs/protocols/openapi.yaml: todas as chaves, inclusive as nulas. */
val contractJson = Json {
    encodeDefaults = true
    namingStrategy = JsonNamingStrategy.SnakeCase
}

private val UTC_MILLIS = DateTimeFormatter.ofPattern("uuuu-MM-dd'T'HH:mm:ss.SSS'Z'").withZone(ZoneOffset.UTC)

fun utc(epochMs: Long): String = UTC_MILLIS.format(Instant.ofEpochMilli(epochMs))

@Serializable
data class EnrollRequest(val enrollmentCode: String)

@Serializable
data class TokenRequest(val devicePublicId: String, val deviceKey: String)

@Serializable
data class ShiftCreateRequest(
    val shiftId: String,
    val startedAt: String,
    val cameraProfile: String,
    val appVersion: String,
)

@Serializable
data class ShiftCloseRequest(val endedAt: String, val discardCounts: DiscardCounts)

@Serializable
data class DiscardCounts(
    val semFix: Int = 0,
    val fixInvalido: Int = 0,
    val fixVelho: Int = 0,
    val precisaoBaixa: Int = 0,
    val velocidadeBaixa: Int = 0,
    val qualidadeImagem: Int = 0,
    val semEspaco: Int = 0,
    val cameraIndisponivel: Int = 0,
) {
    fun plus(reason: Discard) = when (reason) {
        Discard.SEM_FIX -> copy(semFix = semFix + 1)
        Discard.FIX_INVALIDO -> copy(fixInvalido = fixInvalido + 1)
        Discard.FIX_VELHO -> copy(fixVelho = fixVelho + 1)
        Discard.PRECISAO_BAIXA -> copy(precisaoBaixa = precisaoBaixa + 1)
        Discard.VELOCIDADE_BAIXA -> copy(velocidadeBaixa = velocidadeBaixa + 1)
        Discard.QUALIDADE_IMAGEM -> copy(qualidadeImagem = qualidadeImagem + 1)
        Discard.SEM_ESPACO -> copy(semEspaco = semEspaco + 1)
        Discard.CAMERA_INDISPONIVEL -> copy(cameraIndisponivel = cameraIndisponivel + 1)
    }
}

private val UUID_TEXT = Regex("[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
private val SHA256_TEXT = Regex("[0-9a-f]{64}")

/** Não se constrói inválido: um metadado fora do contrato seria um 422 definitivo lá na frente. */
@Serializable
data class CaptureMetadata(
    val photoId: String,
    val shiftId: String,
    val seq: Int,
    val capturedAt: String,
    val gpsAt: String,
    val position: Position,
    val speedMps: Double?,
    val headingDeg: Double?,
    val headingAccuracyDeg: Double? = null,
    val headingSource: String? = null,
    val fixAgeMs: Int? = null,
    val cameraProfile: String,
    val image: Image,
) {
    init {
        require(UUID_TEXT.matches(photoId) && UUID_TEXT.matches(shiftId)) { "UUID" }
        require(seq >= 0) { "seq" }
        OffsetDateTime.parse(capturedAt)
        OffsetDateTime.parse(gpsAt)
        require(speedMps == null || (speedMps >= 0 && speedMps.isFinite())) { "speed_mps" }
        require(headingDeg == null || (headingDeg >= 0 && headingDeg < 360)) { "heading_deg" }
        require(headingAccuracyDeg == null || headingAccuracyDeg in 0.0..180.0) { "heading_accuracy_deg" }
        require(headingSource in setOf(null, "gnss", "bussola")) { "heading_source" }
        require(fixAgeMs == null || fixAgeMs in 0..2000) { "fix_age_ms" }
        require(cameraProfile.length in 1..64) { "camera_profile" }
    }

    @Serializable
    data class Position(val lat: Double, val lon: Double, val accuracyM: Double) {
        init {
            require(lat in -90.0..90.0 && lon in -180.0..180.0) { "position" }
            require(accuracyM >= 0 && accuracyM.isFinite()) { "accuracy_m" }
        }
    }

    @Serializable
    data class Image(val width: Int, val height: Int, val sha256: String) {
        init {
            require(width >= 1 && height >= 1) { "image" }
            require(SHA256_TEXT.matches(sha256)) { "sha256" }
        }
    }
}
