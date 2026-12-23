package br.lupa.asfalto.storage

import android.content.SharedPreferences
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.GeneralSecurityException
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull

/** Só HTTPS; HTTP apenas no debug, para o emulador e a própria máquina (ADR-0003 J-11). */
fun validServerUrl(text: String, debug: Boolean): String? {
    val url = text.trim().toHttpUrlOrNull() ?: return null
    val secure = url.isHttps || (debug && url.host in setOf("10.0.2.2", "localhost"))
    val clean = url.username.isEmpty() && url.password.isEmpty() && url.query == null && url.fragment == null
    return url.toString().trimEnd('/').takeIf { secure && clean }
}

/** Identidade do aparelho. A chave fica cifrada por uma chave AES que não sai do Android Keystore. */
class Enrollment(private val prefs: SharedPreferences) {
    val serverUrl get() = prefs.getString("server_url", null)
    val publicId get() = prefs.getString("public_id", null)
    val cameraProfile get() = prefs.getString("camera_profile", null)

    /** Código do 401 que exige novo cadastro, ou nulo. */
    val blocked get() = prefs.getString("blocked", null)
    val active get() = publicId != null && blocked == null

    /** Instante, no relógio de parede, antes do qual o servidor pediu para não repetir. */
    var notBeforeMs
        get() = prefs.getLong("not_before", 0)
        set(value) = prefs.edit().putLong("not_before", value).apply()

    fun save(serverUrl: String, publicId: String, deviceKey: String, cameraProfile: String?) {
        val cipher = Cipher.getInstance(TRANSFORMATION).apply { init(Cipher.ENCRYPT_MODE, masterKey()) }
        val saved = prefs.edit().clear()
            .putString("server_url", serverUrl)
            .putString("public_id", publicId)
            .putString("camera_profile", cameraProfile)
            .putString("key", encode(cipher.doFinal(deviceKey.encodeToByteArray())))
            .putString("iv", encode(cipher.iv))
            .commit()
        // A chave só é mostrada uma vez pelo servidor: não dá para fingir que gravou.
        check(saved) { "cadastro não gravado" }
    }

    /** Nulo quando não há cadastro ou o Keystore perdeu a chave. */
    fun deviceKey(): String? = try {
        val iv = Base64.decode(prefs.getString("iv", null) ?: return null, Base64.NO_WRAP)
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.DECRYPT_MODE, masterKey(), GCMParameterSpec(128, iv))
        cipher.doFinal(Base64.decode(prefs.getString("key", null), Base64.NO_WRAP)).decodeToString()
    } catch (_: GeneralSecurityException) {
        null
    }

    fun block(code: String) {
        prefs.edit().putString("blocked", code).remove("key").remove("iv").commit()
    }

    private fun encode(bytes: ByteArray) = Base64.encodeToString(bytes, Base64.NO_WRAP)

    private fun masterKey(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(ALIAS, null) as SecretKey?)?.let { return it }
        val purposes = KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore").run {
            init(
                KeyGenParameterSpec.Builder(ALIAS, purposes)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setKeySize(256)
                    .build(),
            )
            generateKey()
        }
    }

    private companion object {
        const val ALIAS = "lupa-device"
        const val TRANSFORMATION = "AES/GCM/NoPadding"
    }
}
