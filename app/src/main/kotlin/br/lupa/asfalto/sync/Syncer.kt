package br.lupa.asfalto.sync

import br.lupa.asfalto.storage.Enrollment
import br.lupa.asfalto.storage.Photo
import br.lupa.asfalto.storage.QueueDao
import br.lupa.asfalto.storage.SendState
import br.lupa.asfalto.storage.Shift
import br.lupa.asfalto.storage.Spool
import br.lupa.asfalto.storage.sha256
import java.io.IOException
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Prazo proposto no ADR-0002 E-05, a confirmar. Conta de quando o aparelho soube da revogação. */
val RETENTION_AFTER_REVOCATION_MS = TimeUnit.DAYS.toMillis(7)

enum class SyncResult { DONE, RETRY, BLOCKED }

/** Uma passada pela fila: turnos, encerramentos e fotos (ADR-0003 J-02 a J-04). Uma por vez, pelo trabalho único. */
class Syncer(
    private val dao: QueueDao,
    private val spool: Spool,
    private val enrollment: Enrollment,
    private val api: Api,
    private val nowMs: () -> Long = System::currentTimeMillis,
) {
    /** Último problema de envio, para a tela. */
    @Volatile var problem: String? = null
        private set

    suspend fun run(): SyncResult = withContext(Dispatchers.IO) {
        if (!enrollment.active) {
            // Alcança a foto que estava sendo gravada quando a revogação chegou.
            schedulePurgeIfRevoked()
            return@withContext SyncResult.BLOCKED
        }
        // O limite superior protege contra relógio de parede corrigido para trás.
        if (enrollment.notBeforeMs - nowMs() in 1..MAX_WAIT_MS) return@withContext SyncResult.RETRY
        dao.requeueInterrupted()

        when (val stop = pass()) {
            null -> {
                problem = null
                SyncResult.DONE
            }
            is Reply.Blocked -> {
                problem = stop.code
                enrollment.block(stop.code)
                schedulePurgeIfRevoked()
                SyncResult.BLOCKED
            }
            is Reply.Retry -> {
                problem = stop.reason
                stop.afterMs?.let { enrollment.notBeforeMs = nowMs() + it }
                SyncResult.RETRY
            }
            else -> error("resposta que não interrompe a passada")
        }
    }

    private suspend fun schedulePurgeIfRevoked() {
        if (enrollment.blocked == "device_revoked") dao.schedulePurge(nowMs() + RETENTION_AFTER_REVOCATION_MS)
    }

    /** Devolve a resposta que interrompeu a passada, ou nulo quando a fila acabou. */
    private suspend fun pass(): Reply? {
        do {
            for (shift in dao.shiftsToSync()) syncShift(shift)?.let { return it }
            dao.rejectPhotosOfRejectedShifts()
            while (true) {
                val photo = dao.nextPhoto() ?: break
                send(photo)?.let { return it }
            }
        } while (dao.shiftsToSync().isNotEmpty())
        return null
    }

    private suspend fun syncShift(shift: Shift): Reply? {
        val id = shift.shiftId
        if (shift.registerState == SendState.pending) {
            val request = ShiftCreateRequest(id, shift.startedAt, shift.cameraProfile, shift.appVersion)
            when (val reply = api.createShift(request).confirming("shift_id", id, 200, 201)) {
                is Reply.Ok -> dao.setRegister(id, SendState.acked)
                is Reply.Final -> {
                    dao.setRegister(id, SendState.rejected, "turno: ${reply.reason}")
                    return null
                }
                else -> return reply
            }
        }
        if (shift.endedAt != null) {
            val request = ShiftCloseRequest(shift.endedAt, shift.discards)
            when (val reply = api.closeShift(id, request).confirming("shift_id", id, 200)) {
                is Reply.Ok -> dao.setClose(id, SendState.acked)
                is Reply.Final -> dao.setClose(id, SendState.rejected, "encerramento: ${reply.reason}")
                else -> return reply
            }
        }
        return null
    }

    private suspend fun send(photo: Photo): Reply? {
        val id = photo.photoId
        val jpeg = try {
            spool.file(id).readBytes()
        } catch (_: IOException) {
            dao.rejectWithoutFile(id, "arquivo_ausente")
            return null
        }
        if (sha256(jpeg) != photo.sha256) {
            dao.reject(id, "arquivo_corrompido")
            return null
        }
        dao.startUpload(id)
        return when (val reply = api.uploadPhoto(photo.metadataJson, jpeg).confirming("photo_id", id, 200, 202)) {
            is Reply.Ok -> {
                // Primeiro o estado, depois o arquivo: se cair aqui, a recuperação termina a limpeza.
                dao.acknowledge(id, nowMs())
                spool.file(id).delete()
                null
            }
            is Reply.Final -> {
                dao.reject(id, reply.reason)
                null
            }
            is Reply.Retry -> {
                dao.requeue(id, reply.reason)
                reply
            }
            is Reply.Blocked -> {
                dao.requeue(id, reply.code)
                reply
            }
        }
    }

    /** Confirmação só vale com o status previsto e o mesmo ID; página de Wi-Fi aberto não confirma nada. */
    private fun Reply.confirming(key: String, id: String, vararg statuses: Int) =
        if (this is Reply.Ok && (status !in statuses || !body.text(key).equals(id, ignoreCase = true))) {
            Reply.Retry("confirmação inválida (HTTP $status)")
        } else {
            this
        }
}
