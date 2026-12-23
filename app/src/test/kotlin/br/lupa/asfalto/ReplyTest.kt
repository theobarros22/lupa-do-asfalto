package br.lupa.asfalto

import br.lupa.asfalto.storage.validServerUrl
import br.lupa.asfalto.sync.Reply
import br.lupa.asfalto.sync.classify
import br.lupa.asfalto.sync.parseRetryAfter
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** ADR-0003 J-03 e J-11. */
class ReplyTest {
    private fun reply(status: Int, code: String? = null, retryAfter: String? = null) =
        classify(status, code?.let { buildJsonObject { put("code", it) } }, retryAfter, nowMs = 0)

    @Test fun finalForTheItem() {
        assertEquals(Reply.Final("404 not_found"), reply(404, "not_found"))
        assertEquals(Reply.Final("409 photo_digest_conflict"), reply(409, "photo_digest_conflict"))
        assertEquals(Reply.Final("422 invalid_image"), reply(422, "invalid_image"))
        assertEquals(Reply.Final("413 payload_too_large"), reply(413))
    }

    @Test fun repeatable() {
        for (status in listOf(302, 400, 403, 408, 429, 500, 502, 503, 504)) {
            assertEquals(Reply.Retry("HTTP $status"), reply(status, "unavailable"))
        }
        assertEquals(Reply.Retry("HTTP 503", 120_000), reply(503, "unavailable", "120"))
        assertEquals(Reply.Retry("HTTP 429", 5_000), reply(429, "rate_limited", "5"))
    }

    @Test fun answerThatIsNotFromTheApiCondemnsNothing() {
        assertTrue(reply(404) is Reply.Retry)
        assertTrue(reply(200) is Reply.Retry)
    }

    @Test fun retryAfterForms() {
        assertNull(parseRetryAfter(null, 0))
        assertNull(parseRetryAfter("logo", 0))
        assertEquals(0L, parseRetryAfter("-3", 0))
        assertEquals(86_400_000L, parseRetryAfter("999999", 0))
        assertEquals(30_000L, parseRetryAfter("Thu, 01 Jan 1970 00:01:00 GMT", 30_000))
        assertEquals(0L, parseRetryAfter("Thu, 01 Jan 1970 00:01:00 GMT", 90_000))
    }

    @Test fun onlyHttpsOutsideDebug() {
        assertEquals("https://api.exemplo.invalid", validServerUrl(" https://api.exemplo.invalid/ ", debug = false))
        assertNull(validServerUrl("http://10.0.2.2:8000", debug = false))
        assertNull(validServerUrl("http://localhost:8000", debug = false))
        assertEquals("http://10.0.2.2:8000", validServerUrl("http://10.0.2.2:8000", debug = true))
        assertEquals("http://localhost:8000", validServerUrl("http://localhost:8000", debug = true))
        for (bad in listOf("http://api.exemplo.invalid", "ftp://10.0.2.2", "", "https://", "https://u:s@h", "https://h/?a=1")) {
            assertNull(bad, validServerUrl(bad, debug = true))
        }
    }
}
