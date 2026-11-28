package dev.lastro.backend

import dev.lastro.sdk.AttestationProvider
import dev.lastro.sdk.KeyStorage
import dev.lastro.sdk.LastroClient
import dev.lastro.sdk.LastroConfig
import dev.lastro.sdk.PinningConfig
import dev.lastro.sdk.PixResult
import dev.lastro.sdk.SoftwareKeyVault
import dev.lastro.sdk.pinnedEngine
import kotlinx.coroutines.runBlocking
import java.io.File
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import java.util.Properties
import kotlin.system.exitProcess

/**
 * Cliente JVM do Banco Lab para os roteiros da POC. Usa o mesmo SDK dos apps (commonMain).
 *
 *   pix --url https://localhost:8443 --valor 1000 [--chave pix@x.example] [--pins-arquivo config/lab-pins.properties]
 *       [--sem-pinning --ca ~/.mitmproxy/mitmproxy-ca-cert.pem]
 *
 * Códigos de saída: 0 aceita, 3 recusada pelo backend, 4 conexão recusada (TLS/pinning), 2 uso.
 */
fun main(args: Array<String>) {
    val opts = args.toList().windowed(2, 1, partialWindows = true)
        .filter { it[0].startsWith("--") }
        .associate { it[0].removePrefix("--") to (it.getOrNull(1)?.takeUnless { v -> v.startsWith("--") } ?: "true") }
    if (args.firstOrNull() != "pix") {
        System.err.println("uso: pix --url <https://...> --valor <centavos> [--chave X] [--pins-arquivo F] [--sem-pinning] [--ca PEM]")
        exitProcess(2)
    }
    val url = opts["url"] ?: "https://localhost:8443"
    val pins = (opts["pins"]?.split(",") ?: loadPins(File(opts["pins-arquivo"] ?: "config/lab-pins.properties")))
    val extraCas = opts["ca"]?.let { listOf(loadCert(File(it.replaceFirst("~", System.getProperty("user.home"))))) } ?: emptyList()
    val pinning = PinningConfig(pins, trustOnlyPins = true, disabledForLab = opts["sem-pinning"] == "true")
    val config = LastroConfig(
        app = "banco-lab-cliente-jvm", platform = "jvm", appVersion = "0.1.0", baseUrl = url,
        pins = pins, pinnedDomains = listOf("localhost"), minimumKeyStorage = KeyStorage.SOFTWARE,
        attestation = AttestationProvider.NONE,
    )
    val client = LastroClient(config, SoftwareKeyVault(), pinnedEngine(pinning, extraCas))
    val code = runBlocking {
        val reg = client.registerDevice()
        if (reg.isFailure) {
            println("""{"resultado":"conexao_recusada","etapa":"registro","detalhe":${quote(rootMessage(reg.exceptionOrNull()!!))}}""")
            return@runBlocking 4
        }
        val result = runCatching { client.sendPix(opts["chave"] ?: "pix@destino.banco-lab.example", opts["valor"]!!.toLong(), opts["descricao"] ?: "poc") }
        result.fold(
            onSuccess = { r ->
                when (r) {
                    is PixResult.Accepted -> {
                        println("""{"resultado":"aceita","trace_id":"${r.traceId}","end_to_end_id":"${r.body.endToEndId}","status":"${r.body.status}"}""")
                        0
                    }
                    is PixResult.Rejected -> {
                        println("""{"resultado":"recusada","http":${r.httpStatus},"erro":"${r.error.code}","trace_id":"${r.traceId}","mensagem":${quote(r.error.message)}}""")
                        3
                    }
                }
            },
            onFailure = {
                println("""{"resultado":"conexao_recusada","etapa":"pix","detalhe":${quote(rootMessage(it))}}""")
                4
            },
        )
    }
    client.close()
    exitProcess(code)
}

private fun rootMessage(t: Throwable): String = generateSequence(t) { it.cause }.last().let { "${it::class.simpleName}: ${it.message}" }

private fun quote(s: String) = "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", " ") + "\""

private fun loadPins(f: File): List<String> {
    require(f.isFile) { "arquivo de pins não encontrado: $f (rode mobile/poc/preparar_tls.sh)" }
    val p = Properties().apply { f.inputStream().use(::load) }
    return listOfNotNull(p.getProperty("pin_principal"), p.getProperty("pin_reserva"))
}

private fun loadCert(f: File): X509Certificate =
    f.inputStream().use { CertificateFactory.getInstance("X.509").generateCertificate(it) as X509Certificate }
