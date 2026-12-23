package br.lupa.asfalto.capture

import android.content.Context
import android.graphics.BitmapFactory
import android.os.SystemClock
import android.util.Size
import android.view.OrientationEventListener
import android.view.Surface
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.ImageProxy
import androidx.camera.core.resolutionselector.AspectRatioStrategy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.lifecycle.awaitInstance
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.LifecycleOwner
import java.io.IOException
import java.util.concurrent.Executor
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull

/** Câmera traseira, só foto. Nenhuma localização é passada ao CameraX, então o EXIF sai sem ela. */
class CameraXSource(private val context: Context, private val owner: LifecycleOwner) : ImageSource {
    private var bound: ImageCapture? = null

    override suspend fun capture(): Shot = withTimeoutOrNull(CAPTURE_TIMEOUT_MS) {
        val capture = bound ?: bind().also { bound = it }
        suspendCancellableCoroutine<Shot> { continuation ->
            // Executor direto: o relógio é lido no aviso de exposição, sem esperar fila.
            capture.takePicture(Executor(Runnable::run), object : ImageCapture.OnImageCapturedCallback() {
                private var elapsedNanos = 0L
                private var wallMs = 0L

                override fun onCaptureStarted() {
                    elapsedNanos = SystemClock.elapsedRealtimeNanos()
                    wallMs = System.currentTimeMillis()
                }

                override fun onCaptureSuccess(image: ImageProxy) {
                    val result = runCatching { image.use { it.toShot(wallMs, elapsedNanos) } }
                    continuation.resumeWith(result)
                }

                override fun onError(exception: ImageCaptureException) = continuation.resumeWithException(exception)
            })
        }
    } ?: throw IOException("câmera não respondeu")

    private suspend fun bind(): ImageCapture = withContext(Dispatchers.Main) {
        val size = ResolutionSelector.Builder()
            .setAspectRatioStrategy(AspectRatioStrategy.RATIO_16_9_FALLBACK_AUTO_STRATEGY)
            .setResolutionStrategy(
                ResolutionStrategy(Size(1920, 1080), ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER),
            )
            .build()
        val capture = ImageCapture.Builder().setResolutionSelector(size).setJpegQuality(85).build()
        val provider = ProcessCameraProvider.awaitInstance(context)
        provider.unbindAll()
        provider.bindToLifecycle(owner, CameraSelector.DEFAULT_BACK_CAMERA, capture)
        followOrientation(capture)
        capture
    }

    /** Aparelho deitado no suporte com a tela em pé: sem isto o EXIF mandaria girar a foto. */
    private fun followOrientation(capture: ImageCapture) {
        val listener = object : OrientationEventListener(context) {
            override fun onOrientationChanged(degrees: Int) {
                if (degrees == ORIENTATION_UNKNOWN) return
                capture.targetRotation = when (degrees) {
                    in 45..134 -> Surface.ROTATION_270
                    in 135..224 -> Surface.ROTATION_180
                    in 225..314 -> Surface.ROTATION_90
                    else -> Surface.ROTATION_0
                }
            }
        }
        listener.enable()
        owner.lifecycle.addObserver(
            LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_DESTROY) listener.disable() },
        )
    }

    private fun ImageProxy.toShot(wallMs: Long, elapsedNanos: Long): Shot {
        val buffer = planes[0].buffer
        val jpeg = ByteArray(buffer.remaining()).also(buffer::get)
        // Dimensões do próprio JPEG, que são as que o servidor confere.
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(jpeg, 0, jpeg.size, bounds)
        if (bounds.outWidth <= 0 || elapsedNanos == 0L) throw IOException("imagem inválida")
        return Shot(jpeg, bounds.outWidth, bounds.outHeight, wallMs, elapsedNanos)
    }

    private companion object {
        const val CAPTURE_TIMEOUT_MS = 5_000L
    }
}
