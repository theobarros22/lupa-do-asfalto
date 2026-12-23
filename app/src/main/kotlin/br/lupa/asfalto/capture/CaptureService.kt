package br.lupa.asfalto.capture

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.PowerManager
import android.os.SystemClock
import androidx.lifecycle.LifecycleService
import androidx.lifecycle.lifecycleScope
import br.lupa.asfalto.App
import br.lupa.asfalto.BuildConfig
import br.lupa.asfalto.R
import br.lupa.asfalto.storage.ShiftDiscards
import br.lupa.asfalto.sync.SyncWorker
import br.lupa.asfalto.ui.MainActivity
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.Job
import kotlinx.coroutines.cancelAndJoin
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/**
 * Captura do turno. Só começa por toque, com a tela visível; não volta sozinha depois de reinício ou morte do
 * processo (START_NOT_STICKY). Sem áudio.
 */
class CaptureService : LifecycleService() {
    private val app get() = application as App
    private var capture: Job? = null
    private var ending = false

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        super.onStartCommand(intent, flags, startId)
        if (intent?.action == ACTION_END) {
            endShift()
        } else if (capture == null) {
            try {
                startForeground(
                    NOTIFICATION_ID,
                    notification(null),
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA or ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION,
                )
                capture = lifecycleScope.launch { captureShift() }
            } catch (_: SecurityException) {
                // Permissão retirada entre o toque e o início: a tela mostra o que falta.
                stopSelf()
            }
        }
        return START_NOT_STICKY
    }

    private suspend fun captureShift() {
        app.ready.await()
        val dao = app.db.dao()
        val shift = app.spool.openShift(app.enrollment.cameraProfile!!, BuildConfig.VERSION_NAME)
        val session = CaptureSession(
            images = app.imageSource(this),
            hasRoom = app.spool::hasRoom,
            save = { shot, fix, ageMs ->
                app.spool.save(shift.shiftId, shot, fix, ageMs)
                SyncWorker.enqueue(this)
            },
            saveCounts = { dao.saveDiscards(ShiftDiscards(shift.shiftId, it)) },
            initial = shift.discards,
            now = SystemClock::elapsedRealtimeNanos,
        )
        val positions = app.positionSource(this)
        // Sem isto a CPU dorme com a tela bloqueada e o relógio de 1 s para.
        val wakeLock = getSystemService(PowerManager::class.java)
            .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "lupa:captura")
        try {
            wakeLock.acquire(TimeUnit.HOURS.toMillis(12))
            positions.start(session::onFix)
            app.session = session
            SyncWorker.enqueue(this)
            var shown: Discard? = null
            while (app.enrollment.active) {
                session.tick()
                if (session.alert != shown) {
                    shown = session.alert
                    getSystemService(NotificationManager::class.java).notify(NOTIFICATION_ID, notification(shown))
                }
                delay(1_000)
            }
        } finally {
            app.session = null
            positions.stop()
            if (wakeLock.isHeld) wakeLock.release()
        }
        // Só chega aqui se o aparelho perdeu a credencial. O turno fica aberto até a pessoa decidir.
        stopSelf()
    }

    private fun endShift() {
        if (ending) return
        ending = true
        lifecycleScope.launch {
            app.ready.await()
            capture?.cancelAndJoin()
            app.spool.endShift()
            SyncWorker.enqueue(this@CaptureService, afterCurrent = true)
            stopSelf()
        }
    }

    private fun notification(alert: Discard?): Notification {
        val channel = NotificationChannel(CHANNEL, getString(R.string.canal_captura), NotificationManager.IMPORTANCE_LOW)
        getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        val open = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE,
        )
        val end = PendingIntent.getService(this, 1, endIntent(this), PendingIntent.FLAG_IMMUTABLE)
        return Notification.Builder(this, CHANNEL)
            .setSmallIcon(R.drawable.ic_lupa)
            .setContentTitle(getString(R.string.captura_ativa))
            .setContentText(alertText(this, alert))
            .setContentIntent(open)
            .setOngoing(true)
            .setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE)
            .addAction(Notification.Action.Builder(null, getString(R.string.encerrar_turno), end).build())
            .build()
    }

    companion object {
        private const val ACTION_END = "br.lupa.asfalto.ENCERRAR"
        private const val CHANNEL = "captura"
        private const val NOTIFICATION_ID = 1

        fun startIntent(context: Context) = Intent(context, CaptureService::class.java)

        fun endIntent(context: Context) = startIntent(context).setAction(ACTION_END)

        fun alertText(context: Context, alert: Discard?) = when (alert) {
            Discard.SEM_ESPACO -> context.getString(R.string.alerta_sem_espaco)
            Discard.CAMERA_INDISPONIVEL -> context.getString(R.string.alerta_camera)
            else -> null
        }
    }
}
