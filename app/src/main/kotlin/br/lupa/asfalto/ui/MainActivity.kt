package br.lupa.asfalto.ui

import android.Manifest.permission.ACCESS_COARSE_LOCATION
import android.Manifest.permission.ACCESS_FINE_LOCATION
import android.Manifest.permission.CAMERA
import android.Manifest.permission.POST_NOTIFICATIONS
import android.content.pm.PackageManager.PERMISSION_GRANTED
import android.location.LocationManager
import android.os.Bundle
import android.os.SystemClock
import android.text.format.DateUtils
import android.text.format.Formatter
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts.RequestMultiplePermissions
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import br.lupa.asfalto.App
import br.lupa.asfalto.BuildConfig
import br.lupa.asfalto.R
import br.lupa.asfalto.capture.CaptureService
import br.lupa.asfalto.capture.Fix
import br.lupa.asfalto.storage.validServerUrl
import br.lupa.asfalto.sync.Reply
import br.lupa.asfalto.sync.SyncWorker
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Tela única, atualizada a cada segundo enquanto visível. */
class MainActivity : ComponentActivity() {
    private val app get() = application as App
    private val requestPermissions = registerForActivityResult(RequestMultiplePermissions()) {}

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.main)
        button(R.id.cadastrar).setOnClickListener { enroll() }
        button(R.id.permitir).setOnClickListener {
            requestPermissions.launch(arrayOf(CAMERA, ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION, POST_NOTIFICATIONS))
        }
        button(R.id.iniciar).setOnClickListener { startForegroundService(CaptureService.startIntent(this)) }
        button(R.id.encerrar).setOnClickListener { startService(CaptureService.endIntent(this)) }
        if (app.enrollment.active) SyncWorker.enqueue(this)
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                app.ready.await()
                while (true) {
                    refresh()
                    delay(1_000)
                }
            }
        }
    }

    private suspend fun refresh() {
        val dao = app.db.dao()
        val enrollment = app.enrollment
        val session = app.session
        val openShift = dao.openShift()
        val camera = granted(CAMERA)
        val location = granted(ACCESS_FINE_LOCATION)
        val gpsOn = getSystemService(LocationManager::class.java).isProviderEnabled(LocationManager.GPS_PROVIDER)

        show(
            R.id.estado_cadastro,
            when {
                enrollment.blocked != null -> getString(R.string.cadastro_bloqueado, enrollment.blocked)
                enrollment.publicId == null -> getString(R.string.cadastro_ausente)
                enrollment.cameraProfile == null -> getString(R.string.cadastro_sem_perfil)
                else -> getString(R.string.cadastro_ativo, enrollment.publicId, enrollment.cameraProfile)
            },
        )
        show(R.id.estado_permissoes, getString(R.string.permissoes, yesNo(camera), yesNo(location)))
        show(
            R.id.estado_turno,
            when {
                session != null -> getString(R.string.turno_ativo)
                openShift != null -> getString(R.string.turno_interrompido)
                else -> getString(R.string.turno_nenhum)
            },
        )
        show(R.id.estado_gps, gpsText(gpsOn, session?.lastFix))
        show(
            R.id.estado_fila,
            resources.getQuantityString(R.plurals.fila, dao.queued(), dao.queued(), size(dao.spoolBytes())),
        )
        show(R.id.estado_espaco, getString(R.string.espaco, size(app.spool.freeBytes())))
        show(
            R.id.estado_envio,
            dao.lastAckMs()?.let { getString(R.string.ultimo_envio, DateUtils.formatDateTime(this, it, DATE_TIME)) }
                ?: getString(R.string.nenhum_envio),
        )
        val problems = listOfNotNull(
            CaptureService.alertText(this, session?.alert),
            app.syncer.problem?.let { getString(R.string.problema_envio, it) },
        ) + dao.rejections().map { getString(R.string.recusadas, it.n, it.error) }
        show(R.id.erros, problems.joinToString("\n").ifEmpty { getString(R.string.sem_erros) })

        visible(R.id.formulario, !enrollment.active && session == null)
        visible(R.id.permitir, !camera || !location || !granted(POST_NOTIFICATIONS))
        visible(R.id.iniciar, session == null)
        visible(R.id.encerrar, openShift != null)
        button(R.id.iniciar).setText(if (openShift == null) R.string.iniciar_turno else R.string.retomar_turno)
        button(R.id.iniciar).isEnabled =
            enrollment.active && enrollment.cameraProfile != null && camera && location && gpsOn
    }

    private fun gpsText(on: Boolean, fix: Fix?) = when {
        !on -> getString(R.string.gps_desligado)
        fix == null -> getString(R.string.gps_sem_posicao)
        else -> {
            val seconds = (SystemClock.elapsedRealtimeNanos() - fix.elapsedNanos) / 1_000_000_000
            getString(R.string.gps_posicao, fix.accuracyM, seconds)
        }
    }

    private fun enroll() {
        val url = validServerUrl(findViewById<EditText>(R.id.servidor).text.toString(), BuildConfig.DEBUG)
        val code = findViewById<EditText>(R.id.codigo).text.toString().trim()
        if (url == null || code.length !in 8..128) {
            show(R.id.resultado_cadastro, getString(R.string.cadastro_dados_invalidos))
            return
        }
        button(R.id.cadastrar).isEnabled = false
        lifecycleScope.launch {
            val reply = withContext(Dispatchers.IO) { app.api.enroll(url, code) }
            show(
                R.id.resultado_cadastro,
                when (reply) {
                    is Reply.Ok -> getString(R.string.cadastro_feito)
                    is Reply.Final -> getString(R.string.cadastro_recusado, reply.reason)
                    is Reply.Retry -> getString(R.string.cadastro_falhou, reply.reason)
                    is Reply.Blocked -> getString(R.string.cadastro_recusado, reply.code)
                },
            )
            findViewById<EditText>(R.id.codigo).text.clear()
            button(R.id.cadastrar).isEnabled = true
            if (reply is Reply.Ok) SyncWorker.enqueue(this@MainActivity)
        }
    }

    private fun button(id: Int) = findViewById<Button>(id)

    private fun show(id: Int, text: String) {
        findViewById<TextView>(id).text = text
    }

    private fun visible(id: Int, visible: Boolean) {
        findViewById<View>(id).visibility = if (visible) View.VISIBLE else View.GONE
    }

    private fun granted(permission: String) = checkSelfPermission(permission) == PERMISSION_GRANTED

    private fun yesNo(value: Boolean) = getString(if (value) R.string.concedida else R.string.falta)

    private fun size(bytes: Long) = Formatter.formatShortFileSize(this, bytes)

    private companion object {
        const val DATE_TIME = DateUtils.FORMAT_SHOW_DATE or DateUtils.FORMAT_SHOW_TIME
    }
}
