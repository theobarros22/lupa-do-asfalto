package br.lupa.asfalto.sync

import android.content.Context
import androidx.work.BackoffPolicy
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import br.lupa.asfalto.App
import java.util.concurrent.TimeUnit

/** Envio em rede não tarifada, com espera crescente a partir de 30 s. O Retry-After é respeitado pelo [Syncer]. */
class SyncWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val app = applicationContext as App
        app.ready.await()
        return when (app.syncer.run()) {
            SyncResult.DONE -> Result.success()
            SyncResult.RETRY -> Result.retry()
            SyncResult.BLOCKED -> {
                PurgeWorker.enqueue(applicationContext)
                Result.success()
            }
        }
    }

    companion object {
        const val NAME = "sincronizar"

        /** [afterCurrent] garante mais uma passada mesmo que a atual já esteja terminando. */
        fun enqueue(context: Context, afterCurrent: Boolean = false) {
            val request = OneTimeWorkRequestBuilder<SyncWorker>()
                .setConstraints(Constraints(requiredNetworkType = NetworkType.UNMETERED))
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
                .build()
            val policy = if (afterCurrent) ExistingWorkPolicy.APPEND_OR_REPLACE else ExistingWorkPolicy.KEEP
            WorkManager.getInstance(context).enqueueUniqueWork(NAME, policy, request)
        }
    }
}

/** Apaga as fotos retidas de aparelho revogado, no fim do prazo. */
class PurgeWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val app = applicationContext as App
        app.ready.await()
        app.spool.purgeExpired()
        return Result.success()
    }

    companion object {
        fun enqueue(context: Context) {
            val request = OneTimeWorkRequestBuilder<PurgeWorker>()
                .setInitialDelay(RETENTION_AFTER_REVOCATION_MS + 60_000, TimeUnit.MILLISECONDS)
                .build()
            WorkManager.getInstance(context).enqueueUniqueWork("expurgo", ExistingWorkPolicy.KEEP, request)
        }
    }
}
