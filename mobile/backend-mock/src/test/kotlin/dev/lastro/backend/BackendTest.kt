package dev.lastro.backend

import dev.lastro.sdk.AttestationProvider
import dev.lastro.sdk.Headers
import dev.lastro.sdk.KeyStorage
import dev.lastro.sdk.LastroClient
import dev.lastro.sdk.LastroConfig
import dev.lastro.sdk.PixResult
import dev.lastro.sdk.SoftwareKeyVault
import dev.lastro.sdk.TraceId
import io.ktor.client.request.header
import io.ktor.client.request.post
import io.ktor.client.request.setBody
import io.ktor.client.statement.bodyAsText
import io.ktor.http.ContentType
import io.ktor.http.HttpStatusCode
import io.ktor.http.contentType
import io.ktor.server.testing.ApplicationTestBuilder
import io.ktor.server.testing.testApplication
import java.io.File
import java.nio.file.Files
import java.time.Instant
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertIs
import kotlin.test.assertTrue

class BackendTest {
    private val spiLog: File = Files.createTempFile("mock-spi", ".log").toFile()

    private val config = LastroConfig(
        app = "teste", platform = "jvm", appVersion = "1", baseUrl = "",
        pins = emptyList(), pinnedDomains = emptyList(), minimumKeyStorage = KeyStorage.SOFTWARE,
        attestation = AttestationProvider.NONE,
    )

    private fun app(
        cfg: BackendConfig = BackendConfig(),
        tamper: (SpiMessage) -> SpiMessage = { it },
        clock: () -> Instant = Instant::now,
        block: suspend ApplicationTestBuilder.(LastroClient) -> Unit,
    ) = testApplication {
        val state = BackendState(cfg, SpiGateway(spi = MockSpi(spiLog), tamper = tamper), clock)
        application { lastroBackend(state) }
        block(LastroClient(config, SoftwareKeyVault(), client.engine))
    }

    @Test
    fun transacaoAssinadaEAceitaETraceIdChegaNoMockSpi() = app { c ->
        c.registerDevice().getOrThrow()
        val r = c.sendPix("pix@destino.example", 15_000, "teste")
        assertIs<PixResult.Accepted>(r)
        assertEquals("ACSC", r.body.status)
        val line = spiLog.readLines().single { r.traceId in it }
        assertTrue("valor_centavos=15000" in line && "assinatura_instituicao=valida" in line, line)
    }

    @Test
    fun valorAlteradoEmTransitoERecusado() = app { c ->
        c.registerDevice().getOrThrow()
        val signed = c.buildSignedTransfer("pix@destino.example", 1_000, "")
        val tampered = signed.body.replace("\"valor_centavos\":1000", "\"valor_centavos\":100000")
        val resp = client.post("/v1/pix/transferencias") {
            header(Headers.TRACE_ID, signed.traceId)
            header(Headers.DEVICE, c.deviceId)
            header(Headers.SIGNATURE, signed.signatureBase64)
            contentType(ContentType.Application.Json)
            setBody(tampered)
        }
        assertEquals(HttpStatusCode.Unauthorized, resp.status)
        assertTrue("assinatura_invalida" in resp.bodyAsText())
        assertFalse(spiLog.readText().contains(signed.traceId), "nada pode chegar ao SPI")
    }

    @Test
    fun replayERecusado() = app { c ->
        c.registerDevice().getOrThrow()
        val s = c.buildSignedTransfer("pix@destino.example", 500, "")
        suspend fun send() = client.post("/v1/pix/transferencias") {
            header(Headers.TRACE_ID, TraceId.new())
            header(Headers.DEVICE, c.deviceId)
            header(Headers.SIGNATURE, s.signatureBase64)
            contentType(ContentType.Application.Json)
            setBody(s.body)
        }
        assertEquals(HttpStatusCode.Created, send().status)
        assertEquals(HttpStatusCode.Conflict, send().status)
    }

    @Test
    fun semTraceIdOuDispositivoDesconhecido() = app { c ->
        c.registerDevice().getOrThrow()
        val s = c.buildSignedTransfer("x", 1, "")
        val semTrace = client.post("/v1/pix/transferencias") {
            header(Headers.DEVICE, c.deviceId); header(Headers.SIGNATURE, s.signatureBase64); setBody(s.body)
        }
        assertEquals(HttpStatusCode.BadRequest, semTrace.status)
        assertTrue("trace_id_invalido" in semTrace.bodyAsText())
        val desconhecido = client.post("/v1/pix/transferencias") {
            header(Headers.TRACE_ID, TraceId.new()); header(Headers.DEVICE, "disp-000"); header(Headers.SIGNATURE, s.signatureBase64); setBody(s.body)
        }
        assertEquals(HttpStatusCode.Unauthorized, desconhecido.status)
    }

    @Test
    fun transacaoForaDaJanelaDeTempo() = app(clock = { Instant.now().plusSeconds(3600) }) { c ->
        // O registro usa o mesmo relógio, então só a transação (criada agora) fica fora da janela.
        c.registerDevice().getOrThrow()
        val r = c.sendPix("x", 1)
        assertIs<PixResult.Rejected>(r)
        assertEquals("transacao_expirada", r.error.code)
    }

    @Test
    fun integridadeValidadaAntesDeAssinarAMensagemSpi() = app(tamper = { it.copy(amountCents = it.amountCents * 10) }) { c ->
        c.registerDevice().getOrThrow()
        val r = c.sendPix("pix@destino.example", 2_000)
        assertIs<PixResult.Rejected>(r)
        assertEquals("integridade_violada", r.error.code)
        assertTrue("valor" in r.error.message)
        assertFalse(spiLog.readText().contains(r.traceId))
    }

    @Test
    fun registroExigeDesafioUnicoEIdDerivadoDaChave() = app { c ->
        val desafio = client.post("/v1/desafios").bodyAsText().substringAfter("\"desafio\":\"").substringBefore("\"")
        val body = """{"dispositivo_id":"disp-falso","plataforma":"jvm","chave_publica":"${dev.lastro.sdk.Base64Url.std(c.key.publicKeySpki())}",
            "armazenamento_chave":"software","atestacao":{"provedor":"nenhum","desafio":"$desafio"}}"""
        val r1 = client.post("/v1/dispositivos") { contentType(ContentType.Application.Json); setBody(body) }
        assertEquals(HttpStatusCode.BadRequest, r1.status)
        assertTrue("dispositivo_invalido" in r1.bodyAsText())
        val r2 = client.post("/v1/dispositivos") { contentType(ContentType.Application.Json); setBody(body) }
        assertTrue("desafio_invalido" in r2.bodyAsText(), "desafio não pode ser reutilizado")
    }

    @Test
    fun atestacaoObrigatoriaRecusaDispositivoSemAtestacao() = app(cfg = BackendConfig(requireAttestation = true)) { c ->
        val r = c.registerDevice()
        assertTrue(r.isFailure)
        assertTrue("atestacao_exigida" in r.exceptionOrNull()!!.message!!)
    }
}
