package br.lupa.asfalto.capture

import android.annotation.SuppressLint
import android.content.Context
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.location.LocationRequest

/** A permissão é conferida pela tela antes de o serviço começar. */
@SuppressLint("MissingPermission")
class GnssSource(private val context: Context) : PositionSource {
    private val manager = context.getSystemService(LocationManager::class.java)
    private var listener: LocationListener? = null

    override fun start(onFix: (Fix) -> Unit) {
        val request = LocationRequest.Builder(1_000)
            .setMinUpdateIntervalMillis(500)
            .setQuality(LocationRequest.QUALITY_HIGH_ACCURACY)
            .build()
        listener = LocationListener { onFix(it.toFix()) }.also {
            manager.requestLocationUpdates(LocationManager.GPS_PROVIDER, request, context.mainExecutor, it)
        }
    }

    override fun stop() {
        listener?.let(manager::removeUpdates)
        listener = null
    }
}

/** O texto do Float evita que 6.2f vire 6.199999809. */
private fun Float.exact() = toString().toDouble()

private fun Location.toFix() = Fix(
    lat = latitude,
    lon = longitude,
    accuracyM = if (hasAccuracy()) accuracy.exact() else null,
    speedMps = if (hasSpeed()) speed.exact() else null,
    elapsedNanos = elapsedRealtimeNanos,
    gpsAtMs = time,
    headingDeg = if (hasBearing()) bearing.exact() else null,
    headingAccuracyDeg = if (hasBearing() && hasBearingAccuracy()) {
        bearingAccuracyDegrees.exact().takeIf { it in 0.0..180.0 }
    } else {
        null
    },
)
