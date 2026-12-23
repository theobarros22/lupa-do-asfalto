package br.lupa.asfalto.storage

import br.lupa.asfalto.capture.Fix
import br.lupa.asfalto.capture.MAX_JPEG_BYTES
import br.lupa.asfalto.capture.Shot
import br.lupa.asfalto.sync.CaptureMetadata
import br.lupa.asfalto.sync.contractJson
import br.lupa.asfalto.sync.utc
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.nio.channels.FileChannel
import java.nio.file.Files
import java.nio.file.StandardCopyOption.ATOMIC_MOVE
import java.nio.file.StandardOpenOption.READ
import java.security.MessageDigest
import java.util.UUID
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

fun sha256(bytes: ByteArray): String =
    MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

data class Recovered(val registered: Int = 0, val discarded: Int = 0)

/**
 * Fila durável: JPEG em arquivo privado e estado no Room.
 *
 * Ordem da gravação: metadados (.json), JPEG (.jpg) e só então a linha da fila. Se o processo morrer antes da
 * linha, [recover] a recria com os metadados guardados, inclusive o mesmo photo_id.
 */
class Spool(
    private val dir: File,
    private val dao: QueueDao,
    private val capBytes: Long = 8L * 1024 * 1024 * 1024,
    private val minFreeBytes: Long = 500L * 1024 * 1024,
    private val newId: () -> String = { UUID.randomUUID().toString() },
    private val nowMs: () -> Long = System::currentTimeMillis,
) {
    init {
        dir.mkdirs()
    }

    fun file(photoId: String) = File(dir, "$photoId.jpg")

    private fun sidecar(photoId: String) = File(dir, "$photoId.json")

    /** Continua o turno interrompido, se houver um. */
    suspend fun openShift(cameraProfile: String, appVersion: String): Shift = dao.openShift()
        ?: Shift(newId(), utc(nowMs()), cameraProfile, appVersion).also { dao.insert(it) }

    suspend fun endShift() {
        dao.openShift()?.let { dao.endShift(it.shiftId, utc(nowMs())) }
    }

    /** O teto só pausa a captura; nada que esteja na fila é apagado para abrir espaço. */
    suspend fun hasRoom() = withContext(Dispatchers.IO) {
        dao.spoolBytes() + MAX_JPEG_BYTES <= capBytes && freeBytes() >= minFreeBytes
    }

    fun freeBytes() = dir.usableSpace

    suspend fun save(shiftId: String, shot: Shot, fix: Fix, fixAgeMs: Int): String = withContext(Dispatchers.IO) {
        val shift = checkNotNull(dao.shift(shiftId))
        val metadata = CaptureMetadata(
            photoId = newId(),
            shiftId = shiftId,
            seq = shift.nextSeq,
            capturedAt = utc(shot.capturedAtMs),
            gpsAt = utc(fix.gpsAtMs),
            position = CaptureMetadata.Position(fix.lat, fix.lon, fix.accuracyM!!),
            speedMps = fix.speedMps,
            headingDeg = fix.headingDeg,
            headingAccuracyDeg = fix.headingAccuracyDeg,
            headingSource = fix.headingDeg?.let { "gnss" },
            fixAgeMs = fixAgeMs,
            cameraProfile = shift.cameraProfile,
            image = CaptureMetadata.Image(shot.width, shot.height, sha256(shot.jpeg)),
        )
        val id = metadata.photoId
        try {
            persistFiles(metadata, shot.jpeg)
            register(metadata)
        } catch (e: Exception) {
            file(id).delete()
            sidecar(id).delete()
            throw e
        }
        sidecar(id).delete()
        id
    }

    internal fun persistFiles(metadata: CaptureMetadata, jpeg: ByteArray) {
        writeAtomic(sidecar(metadata.photoId), contractJson.encodeToString(metadata).encodeToByteArray())
        writeAtomic(file(metadata.photoId), jpeg)
    }

    private suspend fun register(metadata: CaptureMetadata) = dao.enqueue(
        Photo(
            photoId = metadata.photoId,
            shiftId = metadata.shiftId,
            seq = metadata.seq,
            metadataJson = contractJson.encodeToString(metadata),
            sha256 = metadata.image.sha256,
            bytes = file(metadata.photoId).length(),
            queuedAtMs = nowMs(),
        ),
    )

    private fun writeAtomic(target: File, bytes: ByteArray) {
        val temporary = File(dir, "${target.name}.tmp")
        try {
            FileOutputStream(temporary).use {
                it.write(bytes)
                it.fd.sync()
            }
            Files.move(temporary.toPath(), target.toPath(), ATOMIC_MOVE)
        } catch (e: IOException) {
            temporary.delete()
            throw e
        }
        // Sem isto, uma queda de energia pode desfazer o rename.
        FileChannel.open(dir.toPath(), READ).use { it.force(true) }
    }

    /** Roda uma vez por processo, antes de qualquer captura ou envio. */
    suspend fun recover(): Recovered = withContext(Dispatchers.IO) {
        dao.requeueInterrupted()
        dir.listFiles { f -> f.name.endsWith(".tmp") }?.forEach { it.delete() }

        var result = Recovered()
        dir.listFiles { f -> f.name.endsWith(".jpg") }.orEmpty().forEach { jpeg ->
            val row = dao.photo(jpeg.nameWithoutExtension)
            when {
                row?.state == SendState.acked -> jpeg.delete()
                row != null -> Unit
                adopt(jpeg) -> result = result.copy(registered = result.registered + 1)
                else -> {
                    jpeg.delete()
                    result = result.copy(discarded = result.discarded + 1)
                }
            }
        }
        dir.listFiles { f -> f.name.endsWith(".json") }?.forEach { it.delete() }
        dao.pendingPhotos().filterNot { file(it.photoId).exists() }
            .forEach { dao.rejectWithoutFile(it.photoId, "arquivo_ausente") }

        dao.forgetAcknowledged(nowMs() - TimeUnit.DAYS.toMillis(7))
        purgeExpired()
        result
    }

    /** Só entra na fila o arquivo íntegro, com metadados que batem e turno conhecido. */
    private suspend fun adopt(jpeg: File): Boolean {
        val metadata = try {
            contractJson.decodeFromString<CaptureMetadata>(sidecar(jpeg.nameWithoutExtension).readText())
        } catch (_: IOException) {
            return false
        } catch (_: IllegalArgumentException) {
            return false
        }
        if (metadata.image.sha256 != sha256(jpeg.readBytes()) || dao.shift(metadata.shiftId) == null) return false
        register(metadata)
        return true
    }

    /** Única exclusão de foto não confirmada: aparelho revogado, depois do prazo (ADR-0002 E-05). */
    suspend fun purgeExpired() = withContext(Dispatchers.IO) {
        dao.purgeable(nowMs()).forEach {
            file(it.photoId).delete()
            dao.rejectWithoutFile(it.photoId, "apagada_por_revogacao")
        }
    }
}
