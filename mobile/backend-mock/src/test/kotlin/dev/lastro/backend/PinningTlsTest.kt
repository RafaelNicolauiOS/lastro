package dev.lastro.backend

import dev.lastro.sdk.PinningConfig
import dev.lastro.sdk.SpkiPin
import dev.lastro.sdk.pinnedEngine
import io.ktor.client.HttpClient
import io.ktor.client.request.get
import io.ktor.client.statement.bodyAsText
import io.ktor.server.engine.EmbeddedServer
import io.ktor.server.engine.applicationEnvironment
import io.ktor.server.engine.embeddedServer
import io.ktor.server.engine.sslConnector
import io.ktor.server.netty.Netty
import io.ktor.server.netty.NettyApplicationEngine
import io.ktor.server.response.respondText
import io.ktor.server.routing.get
import io.ktor.server.routing.routing
import kotlinx.coroutines.runBlocking
import java.net.ServerSocket
import kotlin.test.AfterTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** Pinning over a real TLS socket: the same trust manager the apps use on JVM/Android. */
class PinningTlsTest {
    private val password = "teste".toCharArray()
    private val serverKey = TestPki.ecKey()
    private val serverCert = TestPki.cert("CN=localhost", serverKey, sanDns = listOf("localhost"))
    private val port = ServerSocket(0).use { it.localPort }
    private val server: EmbeddedServer<NettyApplicationEngine, NettyApplicationEngine.Configuration> =
        embeddedServer(Netty, applicationEnvironment(), configure = {
            sslConnector(TestPki.keyStore(serverCert, serverKey, password), "servidor", { password }, { password }) {
                this.port = this@PinningTlsTest.port
                host = "127.0.0.1"
            }
        }) { routing { get("/saude") { call.respondText("ok") } } }.start(wait = false)

    @AfterTest
    fun stop() = server.stop(100, 500)

    private fun call(pinning: PinningConfig, cas: List<java.security.cert.X509Certificate> = emptyList()): Result<String> = runCatching {
        runBlocking { HttpClient(pinnedEngine(pinning, cas)).use { it.get("https://localhost:$port/saude").bodyAsText() } }
    }

    @Test
    fun pinCorretoConecta() {
        val pin = SpkiPin.of(serverCert.publicKey.encoded)
        assertEquals("ok", call(PinningConfig(listOf(pin), trustOnlyPins = true)).getOrThrow())
    }

    @Test
    fun pinReservaTambemConecta() {
        val pin = SpkiPin.of(serverCert.publicKey.encoded)
        assertEquals("ok", call(PinningConfig(listOf("sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=", pin), trustOnlyPins = true)).getOrThrow())
    }

    @Test
    fun certificadoDeOutroEmissorERecusado() {
        // Simula o mitmproxy: o servidor apresenta um certificado cujo SPKI não está nos pins.
        val outro = SpkiPin.of(TestPki.ecKey().public.encoded)
        val r = call(PinningConfig(listOf(outro), trustOnlyPins = true))
        assertTrue(r.isFailure)
        val msg = generateSequence(r.exceptionOrNull()) { it.cause }.mapNotNull { it.message }.joinToString(" | ")
        assertTrue("pinning" in msg || "certificate" in msg.lowercase(), msg)
    }

    @Test
    fun pinningComValidacaoDeAcExigeAsDuasCoisas() {
        val pin = SpkiPin.of(serverCert.publicKey.encoded)
        // Pin certo, mas o certificado autoassinado não é confiável para a AC do sistema.
        assertTrue(call(PinningConfig(listOf(pin), trustOnlyPins = false)).isFailure)
        // Confiando explicitamente no certificado como AC, as duas verificações passam.
        assertEquals("ok", call(PinningConfig(listOf(pin), trustOnlyPins = false), listOf(serverCert)).getOrThrow())
    }
}
