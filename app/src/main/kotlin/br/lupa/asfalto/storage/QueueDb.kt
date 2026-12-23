package br.lupa.asfalto.storage

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Embedded
import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.Index
import androidx.room.Insert
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase
import androidx.room.Transaction
import androidx.room.Update
import br.lupa.asfalto.sync.DiscardCounts

/** Os nomes são gravados no banco como estão. */
@Suppress("EnumEntryName")
enum class SendState { pending, uploading, acked, rejected }

@Entity(tableName = "shift")
data class Shift(
    @PrimaryKey val shiftId: String,
    val startedAt: String,
    val cameraProfile: String,
    val appVersion: String,
    val endedAt: String? = null,
    val nextSeq: Int = 0,
    val registerState: SendState = SendState.pending,
    val closeState: SendState = SendState.pending,
    val error: String? = null,
    @Embedded val discards: DiscardCounts = DiscardCounts(),
)

data class ShiftDiscards(val shiftId: String, @Embedded val discards: DiscardCounts)

@Entity(
    tableName = "photo",
    foreignKeys = [ForeignKey(Shift::class, parentColumns = ["shiftId"], childColumns = ["shiftId"])],
    indices = [Index("shiftId", "seq", unique = true), Index("state")],
)
data class Photo(
    @PrimaryKey val photoId: String,
    val shiftId: String,
    val seq: Int,
    /** Exatamente o texto enviado, em toda tentativa. */
    val metadataJson: String,
    val sha256: String,
    /** Bytes ocupados no spool; zero quando o arquivo já não existe. */
    val bytes: Long,
    val queuedAtMs: Long,
    val state: SendState = SendState.pending,
    val attempts: Int = 0,
    val error: String? = null,
    val ackedAtMs: Long? = null,
    /** Prazo de retenção depois da revogação do aparelho (ADR-0002 E-05). */
    val purgeAtMs: Long? = null,
)

data class ErrorCount(val error: String, val n: Int)

@Dao
interface QueueDao {
    // Turno
    @Insert suspend fun insert(shift: Shift)

    @Query("SELECT * FROM shift WHERE shiftId = :id")
    suspend fun shift(id: String): Shift?

    @Query("SELECT * FROM shift WHERE endedAt IS NULL LIMIT 1")
    suspend fun openShift(): Shift?

    @Update(entity = Shift::class)
    suspend fun saveDiscards(discards: ShiftDiscards)

    @Query("UPDATE shift SET endedAt = :endedAt WHERE shiftId = :id AND endedAt IS NULL")
    suspend fun endShift(id: String, endedAt: String)

    @Query("UPDATE shift SET nextSeq = MAX(nextSeq, :seq + 1) WHERE shiftId = :id")
    suspend fun advanceSeq(id: String, seq: Int)

    @Query(
        """SELECT * FROM shift WHERE registerState = 'pending'
           OR (registerState = 'acked' AND endedAt IS NOT NULL AND closeState = 'pending') ORDER BY startedAt""",
    )
    suspend fun shiftsToSync(): List<Shift>

    @Query("UPDATE shift SET registerState = :state, error = :error WHERE shiftId = :id")
    suspend fun setRegister(id: String, state: SendState, error: String? = null)

    @Query("UPDATE shift SET closeState = :state, error = :error WHERE shiftId = :id")
    suspend fun setClose(id: String, state: SendState, error: String? = null)

    // Foto
    @Insert suspend fun insert(photo: Photo)

    @Transaction
    suspend fun enqueue(photo: Photo) {
        insert(photo)
        advanceSeq(photo.shiftId, photo.seq)
    }

    @Query("SELECT * FROM photo WHERE photoId = :id")
    suspend fun photo(id: String): Photo?

    @Query("SELECT * FROM photo WHERE state = 'pending'")
    suspend fun pendingPhotos(): List<Photo>

    /** Quem já falhou vai para o fim: um item problemático não segura os demais. */
    @Query(
        """SELECT photo.* FROM photo JOIN shift USING (shiftId)
           WHERE photo.state = 'pending' AND registerState = 'acked'
           ORDER BY attempts, queuedAtMs, seq LIMIT 1""",
    )
    suspend fun nextPhoto(): Photo?

    @Query("UPDATE photo SET state = 'uploading', attempts = attempts + 1 WHERE photoId = :id")
    suspend fun startUpload(id: String)

    @Query("UPDATE photo SET state = 'pending' WHERE state = 'uploading'")
    suspend fun requeueInterrupted()

    @Query("UPDATE photo SET state = 'pending', error = :error WHERE photoId = :id")
    suspend fun requeue(id: String, error: String)

    @Query("UPDATE photo SET state = 'acked', error = NULL, ackedAtMs = :nowMs, bytes = 0 WHERE photoId = :id")
    suspend fun acknowledge(id: String, nowMs: Long)

    @Query("UPDATE photo SET state = 'rejected', error = :error WHERE photoId = :id")
    suspend fun reject(id: String, error: String)

    @Query("UPDATE photo SET state = 'rejected', error = :error, bytes = 0 WHERE photoId = :id")
    suspend fun rejectWithoutFile(id: String, error: String)

    @Query(
        """UPDATE photo SET state = 'rejected', error = 'turno_recusado' WHERE state = 'pending'
           AND shiftId IN (SELECT shiftId FROM shift WHERE registerState = 'rejected')""",
    )
    suspend fun rejectPhotosOfRejectedShifts()

    @Query("UPDATE photo SET purgeAtMs = :atMs WHERE state != 'acked' AND purgeAtMs IS NULL")
    suspend fun schedulePurge(atMs: Long)

    @Query("SELECT * FROM photo WHERE state != 'acked' AND bytes > 0 AND purgeAtMs <= :nowMs")
    suspend fun purgeable(nowMs: Long): List<Photo>

    @Query("DELETE FROM photo WHERE state = 'acked' AND ackedAtMs < :beforeMs")
    suspend fun forgetAcknowledged(beforeMs: Long)

    // Tela
    @Query("SELECT COALESCE(SUM(bytes), 0) FROM photo")
    suspend fun spoolBytes(): Long

    @Query("SELECT COUNT(*) FROM photo WHERE state IN ('pending', 'uploading')")
    suspend fun queued(): Int

    @Query("SELECT MAX(ackedAtMs) FROM photo")
    suspend fun lastAckMs(): Long?

    @Query(
        """SELECT error, COUNT(*) AS n FROM (
             SELECT error FROM photo WHERE state = 'rejected'
             UNION ALL SELECT error FROM shift WHERE registerState = 'rejected' OR closeState = 'rejected'
           ) WHERE error IS NOT NULL GROUP BY error ORDER BY n DESC""",
    )
    suspend fun rejections(): List<ErrorCount>
}

@Database(entities = [Shift::class, Photo::class], version = 1)
abstract class QueueDb : RoomDatabase() {
    abstract fun dao(): QueueDao
}
