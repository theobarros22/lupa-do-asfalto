package br.lupa.asfalto

import android.Manifest
import android.content.Context
import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.security.NetworkSecurityPolicy
import androidx.room.Room
import androidx.room.testing.MigrationTestHelper
import br.lupa.asfalto.storage.QueueDb
import br.lupa.asfalto.storage.SendState
import br.lupa.asfalto.sync.Reply
import java.io.File
import kotlinx.coroutines.runBlocking
import mockwebserver3.Dispatcher
import mockwebserver3.MockWebServer
import mockwebserver3.RecordedRequest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

/** Banco, cadastro no Keystore, backup, permissões e transporte. */
class PlatformTest {
    private val context: Context = instrumentation.targetContext

    @get:Rule val migrations = MigrationTestHelper(instrumentation, QueueDb::class.java)

    @Test fun exportedSchemaOpensInTheCurrentVersion() = runBlocking {
        migrations.createDatabase("migracao.db", 1).use {
            it.execSQL(
                """INSERT INTO shift VALUES ('t', '2026-12-07T14:20:00.000Z', 'front-fixed-v1', '0.1.0', NULL, 1,
                   'pending', 'pending', NULL, 0, 0, 0, 0, 0, 0, 0, 0)""",
            )
            it.execSQL("INSERT INTO photo VALUES ('p', 't', 0, '{}', 'abc', 3, 1, 'uploading', 1, NULL, NULL, NULL)")
        }
        val db = Room.databaseBuilder(context, QueueDb::class.java, "migracao.db").build()
        try {
            assertEquals(SendState.uploading, db.dao().photo("p")!!.state)
        } finally {
            db.close()
            context.deleteDatabase("migracao.db")
        }
    }

    @Test fun enrollmentKeepsTheKeyEncryptedAndOutOfTheLog() = runBlocking {
        val key = "chave-que-nao-pode-vazar-91827364"
        val server = MockWebServer()
        server.dispatcher = object : Dispatcher() {
            override fun dispatch(request: RecordedRequest) =
                if (request.body!!.utf8() == """{"enrollment_code":"codigo-bom"}""") {
                    FakeServer.reply(
                        201,
                        """{"device_public_id":"dev_x","device_key":"$key","camera_profile":"front-fixed-v1"}""",
                    )
                } else {
                    FakeServer.error(401, "credential_invalid")
                }
        }
        server.start()
        val url = "http://localhost:${server.port}"
        Rig().use { rig ->
            assertEquals(Reply.Final("credential_invalid"), rig.api.enroll(url, "codigo-usado"))
            assertEquals(DEVICE_KEY, rig.enrollment.deviceKey())
            assertTrue(rig.api.enroll(url, "codigo-bom") is Reply.Ok)
            assertEquals("dev_x", rig.enrollment.publicId)
            assertEquals("front-fixed-v1", rig.enrollment.cameraProfile)
            assertEquals(key, rig.enrollment.deviceKey())
            val files = File(context.dataDir, "shared_prefs").walk().filter { it.isFile }.map { it.readText() }.toList()
            assertTrue(files.any { "dev_x" in it })
            assertFalse(files.any { key in it })
            assertFalse(key in shell("logcat -d"))
        }
        server.close()
    }

    @Test fun nothingGoesToBackupAndThereIsNoAudio() {
        assertEquals(0, context.applicationInfo.flags and ApplicationInfo.FLAG_ALLOW_BACKUP)
        val requested = context.packageManager
            .getPackageInfo(context.packageName, PackageManager.GET_PERMISSIONS).requestedPermissions!!
        assertFalse(Manifest.permission.RECORD_AUDIO in requested)
        assertFalse(Manifest.permission.ACCESS_BACKGROUND_LOCATION in requested)
    }

    @Test fun cleartextOnlyForTheDebugHosts() {
        val policy = NetworkSecurityPolicy.getInstance()
        assertTrue(policy.isCleartextTrafficPermitted("10.0.2.2"))
        assertTrue(policy.isCleartextTrafficPermitted("localhost"))
        assertFalse(policy.isCleartextTrafficPermitted("api.exemplo.invalid"))
        assertFalse(policy.isCleartextTrafficPermitted("10.0.2.3"))
    }
}
