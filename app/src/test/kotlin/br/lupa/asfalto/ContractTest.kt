package br.lupa.asfalto

import br.lupa.asfalto.sync.CaptureMetadata
import br.lupa.asfalto.sync.DiscardCounts
import br.lupa.asfalto.sync.ShiftCloseRequest
import br.lupa.asfalto.sync.ShiftCreateRequest
import br.lupa.asfalto.sync.contractJson
import br.lupa.asfalto.sync.utc
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.decodeFromJsonElement
import kotlinx.serialization.json.encodeToJsonElement
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Fixtures comuns de docs/protocols/fixtures, lidas no lugar. */
class ContractTest {
    private fun fixture(name: String) =
        Json.parseToJsonElement(checkNotNull(javaClass.getResource("/$name")).readText()).jsonObject

    private val cases = fixture("capture-metadata.json")
    private val valid = cases.getValue("valid").jsonObject

    private fun JsonObject.with(path: List<String>, value: JsonElement?): JsonObject {
        val key = path.first()
        val next = if (path.size == 1) value else getValue(key).jsonObject.with(path.drop(1), value)
        return JsonObject(if (next == null) this - key else this + (key to next))
    }

    private fun variant(case: JsonObject): JsonObject {
        val unset = case["unset"]?.jsonPrimitive?.content
        val start = if (unset == null) valid else valid.with(unset.split("."), null)
        return case["set"]?.jsonObject.orEmpty().entries.fold(start) { acc, (path, value) ->
            acc.with(path.split("."), value)
        }
    }

    /** Compara -90 com -90.0 e chave ausente com nula; o resto é exato. */
    private fun normal(element: JsonElement): Any? = when (element) {
        is JsonObject -> element.filterValues { it !is JsonNull }.mapValues { normal(it.value) }
        is JsonPrimitive -> if (element.isString) element.content else element.content.toDoubleOrNull() ?: element.content
        else -> error("lista inesperada")
    }

    private fun roundTrip(element: JsonObject) =
        contractJson.encodeToJsonElement(contractJson.decodeFromJsonElement<CaptureMetadata>(element)).jsonObject

    @Test fun acceptedVariantsSurviveTheRoundTrip() {
        val accepted = cases.getValue("accepted").jsonArray.map { it.jsonObject }
        assertEquals(8, accepted.size)
        assertEquals(normal(valid), normal(roundTrip(valid)))
        for (case in accepted) {
            val body = variant(case)
            assertEquals(case["name"].toString(), normal(body), normal(roundTrip(body)))
        }
    }

    @Test fun rejectedVariantsAreNeverEmitted() {
        val rejected = cases.getValue("rejected").jsonArray.map { it.jsonObject }
        assertEquals(37, rejected.size)
        for (case in rejected) {
            val body = variant(case)
            // Ou o modelo recusa, ou o que ele emitiria já não é o corpo recusado (número entre aspas).
            val emitted = runCatching { roundTrip(body) }.getOrNull()
            if (emitted != null) assertNotEquals(case["name"].toString(), normal(body), normal(emitted))
        }
        val recovered = rejected.filter { runCatching { roundTrip(variant(it)) }.isSuccess }
        assertEquals(listOf("lat as text"), recovered.map { it.getValue("name").jsonPrimitive.content })
    }

    @Test fun requiredNullsAreSent() {
        val body = roundTrip(valid.with(listOf("speed_mps"), JsonNull).with(listOf("heading_deg"), JsonNull))
        assertEquals(JsonNull, body["speed_mps"])
        assertEquals(JsonNull, body["heading_deg"])
    }

    @Test fun commonCaptureShiftBodiesMatch() {
        val common = fixture("captura-sintetica.json")
        val shift = common.getValue("shift").jsonObject
        val close = common.getValue("close").jsonObject
        assertEquals(shift, contractJson.encodeToJsonElement(contractJson.decodeFromJsonElement<ShiftCreateRequest>(shift)))
        assertEquals(close, contractJson.encodeToJsonElement(contractJson.decodeFromJsonElement<ShiftCloseRequest>(close)))
        val metadata = common.getValue("metadata").jsonObject
        assertEquals(normal(metadata), normal(roundTrip(metadata)))
    }

    @Test fun discardListIsTheClosedList() {
        val expected = fixture("captura-sintetica.json").getValue("close").jsonObject.getValue("discard_counts").jsonObject
        assertEquals(expected.keys, contractJson.encodeToJsonElement(DiscardCounts()).jsonObject.keys)
        for (reason in br.lupa.asfalto.capture.Discard.entries) {
            val sent = contractJson.encodeToJsonElement(DiscardCounts().plus(reason)).jsonObject
            assertEquals("1", sent.getValue(reason.name.lowercase()).jsonPrimitive.content)
            assertTrue((sent - reason.name.lowercase()).values.all { it.jsonPrimitive.content == "0" })
        }
    }

    @Test fun instantsAreUtcWithMilliseconds() {
        assertEquals("2026-12-07T14:25:10.000Z", utc(1_796_653_510_000))
        assertEquals("2026-12-07T14:25:10.123Z", utc(1_796_653_510_123))
    }
}
