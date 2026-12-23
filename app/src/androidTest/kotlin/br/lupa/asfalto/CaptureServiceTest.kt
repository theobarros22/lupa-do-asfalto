package br.lupa.asfalto

import android.app.NotificationManager
import android.content.Intent
import android.graphics.BitmapFactory
import android.location.Location
import android.location.LocationManager
import android.location.provider.ProviderProperties
import android.media.ExifInterface
import android.os.SystemClock
import android.widget.Button
import br.lupa.asfalto.capture.CameraXSource
import br.lupa.asfalto.capture.Fix
import br.lupa.asfalto.capture.GnssSource
import br.lupa.asfalto.capture.ImageSource
import br.lupa.asfalto.capture.PositionSource
import br.lupa.asfalto.storage.Photo
import br.lupa.asfalto.storage.sha256
import br.lupa.asfalto.sync.CaptureMetadata
import br.lupa.asfalto.sync.contractJson
import br.lupa.asfalto.ui.MainActivity
import kotlin.concurrent.thread
import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test

/** Serviço e tela de verdade, com câmera emulada e GPS simulado. Não substitui aparelho em rota (ADR-0003 J-12). */
class CaptureServiceTest {
    private val context = instrumentation.targetContext
    private val dao = app.db.dao()
    private lateinit var activity: MainActivity

    @Before fun prepare() {
        for (name in listOf("CAMERA", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "POST_NOTIFICATIONS")) {
            instrumentation.uiAutomation.grantRuntimePermission(context.packageName, "android.permission.$name")
        }
        shell("appops set ${context.packageName} android:mock_location allow")
        shell("input keyevent KEYCODE_WAKEUP")
        shell("wm dismiss-keyguard")
        runBlocking { app.ready.await() }
        app.db.clearAllTables()
        app.spoolDir.listFiles()!!.forEach { it.delete() }
        // Endereço que não existe: aqui só interessa a captura.
        app.enrollment.save("https://api.exemplo.invalid", "dev_sintetico", DEVICE_KEY, "front-fixed-v1")
        val intent = Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        activity = instrumentation.startActivitySync(intent) as MainActivity
    }

    @After fun finish() {
        shell("input keyevent KEYCODE_WAKEUP")
        context.stopService(br.lupa.asfalto.capture.CaptureService.startIntent(context))
        waitUntil("serviço parado") { app.session == null }
        app.imageSource = { CameraXSource(it, it) }
        app.positionSource = ::GnssSource
        instrumentation.runOnMainSync { activity.finish() }
        context.deleteSharedPreferences("cadastro")
    }

    private fun tap(id: Int) {
        val button = activity.findViewById<Button>(id)
        waitUntil("botão liberado") { button.isShown && button.isEnabled }
        instrumentation.runOnMainSync { button.performClick() }
    }

    private fun queue(): List<Photo> = runBlocking { dao.pendingPhotos() }.sortedBy { it.seq }

    @Test fun capturesWithCameraAndGpsIncludingScreenOffAndEndsFromTheNotification() {
        val manager = context.getSystemService(LocationManager::class.java)
        val gps = LocationManager.GPS_PROVIDER
        manager.addTestProvider(
            gps,
            ProviderProperties.Builder().setHasSpeedSupport(true).setHasBearingSupport(true)
                .setAccuracy(ProviderProperties.ACCURACY_FINE).build(),
        )
        manager.setTestProviderEnabled(gps, true)
        val driving = thread {
            var step = 0
            try {
                while (true) {
                    manager.setTestProviderLocation(
                        gps,
                        Location(gps).apply {
                            latitude = -23.5505 + 0.0002 * step++ // cerca de 22 m por segundo
                            longitude = -46.6333
                            accuracy = 6.2f
                            speed = 22f
                            bearing = 0f
                            bearingAccuracyDegrees = 4.5f
                            time = System.currentTimeMillis()
                            elapsedRealtimeNanos = SystemClock.elapsedRealtimeNanos()
                        },
                    )
                    Thread.sleep(500)
                }
            } catch (_: InterruptedException) {
                // fim do percurso
            }
        }
        try {
            tap(R.id.iniciar)
            waitUntil("duas fotos na fila") { queue().size >= 2 }
            val services = shell("dumpsys activity services ${context.packageName}")
            assertTrue(services, "isForeground=true" in services)

            shell("input keyevent KEYCODE_SLEEP")
            val withScreenOn = queue().size
            waitUntil("mais duas com a tela apagada") { queue().size >= withScreenOn + 2 }

            val notification = context.getSystemService(NotificationManager::class.java).activeNotifications
                .single { it.id == 1 }.notification
            notification.actions.single().actionIntent.send()
            waitUntil("turno encerrado") { runBlocking { dao.openShift() } == null && app.session == null }
        } finally {
            driving.interrupt()
            driving.join()
            manager.removeTestProvider(gps)
        }

        val photos = queue()
        assertEquals("sequência sem buraco", photos.indices.toList(), photos.map { it.seq })
        for (photo in photos) {
            val file = app.spool.file(photo.photoId)
            val metadata = contractJson.decodeFromString<CaptureMetadata>(photo.metadataJson)
            assertEquals(photo.sha256, sha256(file.readBytes()))
            val bitmap = BitmapFactory.decodeFile(file.path)
            assertEquals(metadata.image.width to metadata.image.height, bitmap.width to bitmap.height)
            assertFalse("EXIF sem localização", ExifInterface(file.path).getLatLong(FloatArray(2)))
            assertNotNull(metadata.fixAgeMs)
            assertEquals("gnss", metadata.headingSource)
            assertEquals(0.0, metadata.headingDeg!!, 0.0)
            assertEquals(6.2, metadata.position.accuracyM, 0.0)
        }
        assertTrue(runBlocking { dao.shiftsToSync() }.single().endedAt != null)
    }

    @Test fun revocationStopsTheCapture() {
        app.imageSource = {
            object : ImageSource {
                override suspend fun capture() =
                    Fixture.shot(SystemClock.elapsedRealtimeNanos(), System.currentTimeMillis())
            }
        }
        app.positionSource = {
            object : PositionSource {
                override fun start(onFix: (Fix) -> Unit) = onFix(Fixture.fix(SystemClock.elapsedRealtimeNanos()))
                override fun stop() = Unit
            }
        }
        tap(R.id.iniciar)
        waitUntil("primeira foto") { queue().size == 1 }

        app.enrollment.block("device_revoked")

        waitUntil("captura parada") { app.session == null }
        assertEquals(1, queue().size)
        assertNotNull("o turno fica para a pessoa decidir", runBlocking { dao.openShift() })
        waitUntil("aviso na tela") {
            val text = activity.findViewById<android.widget.TextView>(R.id.estado_cadastro).text
            "device_revoked" in text && !activity.findViewById<Button>(R.id.iniciar).isEnabled
        }
    }
}
