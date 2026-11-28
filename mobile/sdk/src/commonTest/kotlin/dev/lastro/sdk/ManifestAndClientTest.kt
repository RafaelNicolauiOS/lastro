package dev.lastro.sdk

import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.client.engine.mock.toByteArray
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertIs
import kotlin.test.assertTrue

/** Deterministic fake key: "signature" = SHA-256 of the data, so the test can recompute it. */
private class FakeKey(override val storage: KeyStorage) : DeviceKey {
    override val alias = "fake"
    override fun publicKeySpki() = byteArrayOf(9, 9, 9)
    override fun sign(data: ByteArray) = sha256(data)
    override fun tryExportPrivateKey() = ExportAttempt(false, "fake")
}

private class FakeVault(val storage: KeyStorage) : KeyVault {
    override fun getOrCreate(alias: String): DeviceKey = FakeKey(storage)
}

class ManifestAndClientTest {
    private val config = LastroConfig(
        app = "banco-lab-teste",
        platform = "android",
        appVersion = "1.0",
        baseUrl = "https://api.banco-lab.example",
        pins = listOf("sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=", "sha256/BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB="),
        pinnedDomains = listOf("api.banco-lab.example"),
        minimumKeyStorage = KeyStorage.TEE,
        attestation = AttestationProvider.PLAY_INTEGRITY,
    )

    @Test
    fun manifestoRefleteAConfiguracao() {
        val json = Json.parseToJsonElement(SecurityManifest.from(config, "2026-11-28T12:00:00Z").toJson()).jsonObject
        assertEquals("lastro-mobile-manifest/1", json["formato"]!!.jsonPrimitive.content)
        val sig = json["assinatura_transacao"]!!.jsonObject
        assertEquals("tee", sig["armazenamento_chave"]!!.jsonPrimitive.content)
        assertEquals("false", sig["exportavel"]!!.jsonPrimitive.content)
        assertEquals("play_integrity", json["atestacao"]!!.jsonObject["provedor"]!!.jsonPrimitive.content)
        assertEquals("X-Trace-Id", json["trace_id"]!!.jsonObject["cabecalho"]!!.jsonPrimitive.content)
    }

    @Test
    fun configRejeitaPinMalFormado() {
        assertFailsWith<IllegalArgumentException> { config.copy(pins = listOf("md5/xx")) }
    }

    @Test
    fun clienteAssinaCorpoCanonicoEEnviaTraceId() = runTest {
        var captured: Map<String, String?> = emptyMap()
        var body = ""
        val engine = MockEngine { req ->
            body = req.body.toByteArray().decodeToString()
            captured = listOf(Headers.TRACE_ID, Headers.SIGNATURE, Headers.DEVICE).associateWith { req.headers[it] }
            respond(
                """{"end_to_end_id":"E1","trace_id":"${req.headers[Headers.TRACE_ID]}","status":"ACSC"}""",
                HttpStatusCode.Created,
                headersOf(HttpHeaders.ContentType, "application/json"),
            )
        }
        val client = LastroClient(config, FakeVault(KeyStorage.STRONGBOX), engine)
        val result = client.sendPix("pix@destino.example", 12_345, "aluguel")
        assertIs<PixResult.Accepted>(result)
        assertTrue(TraceId.isValid(captured[Headers.TRACE_ID]))
        assertEquals(result.traceId, captured[Headers.TRACE_ID])
        assertEquals(Canonical.encode(Json.parseToJsonElement(body)), body)
        val expectedSig = Base64Url.std(sha256(Canonical.signingBytes(Json.parseToJsonElement(body))))
        assertEquals(expectedSig, captured[Headers.SIGNATURE])
        assertTrue(captured[Headers.DEVICE]!!.startsWith("disp-"))
        assertTrue(body.contains("\"valor_centavos\":12345"))
    }

    @Test
    fun clienteTraduzRecusaDoBackend() = runTest {
        val engine = MockEngine {
            respond("""{"erro":"assinatura_invalida","mensagem":"não confere"}""", HttpStatusCode.Unauthorized,
                headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val r = LastroClient(config, FakeVault(KeyStorage.TEE), engine).sendPix("x", 1)
        assertIs<PixResult.Rejected>(r)
        assertEquals(401, r.httpStatus)
        assertEquals("assinatura_invalida", r.error.code)
    }

    @Test
    fun recusaChaveAbaixoDoMinimo() {
        val client = LastroClient(config, FakeVault(KeyStorage.SOFTWARE), MockEngine { respond("") })
        assertFailsWith<HardwareKeyUnavailableException> { client.key }
    }
}
