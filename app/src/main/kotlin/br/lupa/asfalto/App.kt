package br.lupa.asfalto

import android.app.Application
import android.content.Context
import androidx.room.Room
import br.lupa.asfalto.capture.CameraXSource
import br.lupa.asfalto.capture.CaptureService
import br.lupa.asfalto.capture.CaptureSession
import br.lupa.asfalto.capture.GnssSource
import br.lupa.asfalto.capture.ImageSource
import br.lupa.asfalto.capture.PositionSource
import br.lupa.asfalto.storage.Enrollment
import br.lupa.asfalto.storage.QueueDb
import br.lupa.asfalto.storage.Recovered
import br.lupa.asfalto.storage.Spool
import br.lupa.asfalto.sync.Api
import br.lupa.asfalto.sync.Syncer
import java.io.File
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async

class App : Application() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    val db by lazy { Room.databaseBuilder(this, QueueDb::class.java, "fila.db").build() }
    val enrollment by lazy { Enrollment(getSharedPreferences("cadastro", Context.MODE_PRIVATE)) }
    val spoolDir by lazy { File(filesDir, "spool") }
    val spool by lazy { Spool(spoolDir, db.dao()) }
    val api by lazy { Api(enrollment) }
    val syncer by lazy { Syncer(db.dao(), spool, enrollment, api) }

    /** Captura, envio e tela esperam a recuperação da fila. */
    lateinit var ready: Deferred<Recovered>
        private set

    /** Turno em captura neste processo. Nulo com turno aberto no banco significa turno interrompido. */
    @Volatile var session: CaptureSession? = null

    // Trocadas nos testes pela captura sintética.
    var imageSource: (CaptureService) -> ImageSource = { CameraXSource(it, it) }
    var positionSource: (Context) -> PositionSource = ::GnssSource

    override fun onCreate() {
        super.onCreate()
        ready = scope.async { spool.recover() }
    }
}
