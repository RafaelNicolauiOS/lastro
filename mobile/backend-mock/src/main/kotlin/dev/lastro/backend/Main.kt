package dev.lastro.backend

import io.ktor.server.engine.applicationEnvironment
import io.ktor.server.engine.connector
import io.ktor.server.engine.embeddedServer
import io.ktor.server.engine.sslConnector
import io.ktor.server.netty.Netty
import java.io.File
import java.security.KeyStore

/**
 * Backend mock do Banco Lab. Variáveis:
 *  LASTRO_TLS_P12       keystore PKCS#12 gerado por mobile/poc/preparar_tls.sh (padrão: config/lab-tls/servidor.p12)
 *  LASTRO_TLS_SENHA     senha do keystore de laboratório (padrão: a do script)
 *  LASTRO_SPI_LOG       arquivo de log do mock SPI (padrão: build/mock-spi/mock-spi.log)
 *  LASTRO_APP_ID        TEAMID.bundle para validar App Attest (opcional)
 *  LASTRO_EXIGIR_ATESTACAO  true para recusar dispositivos sem atestação
 */
fun main() {
    val env = System.getenv()
    val p12 = File(env["LASTRO_TLS_P12"] ?: "config/lab-tls/servidor.p12")
    val password = (env["LASTRO_TLS_SENHA"] ?: "lastro-lab-somente-local").toCharArray()
    val spiLog = File(env["LASTRO_SPI_LOG"] ?: "build/mock-spi/mock-spi.log")
    val httpsPort = env["LASTRO_HTTPS_PORTA"]?.toInt() ?: 8443
    val appAttest = env["LASTRO_APP_ID"]?.let { AppAttestVerifier(it) }
    val state = BackendState(
        BackendConfig(requireAttestation = env["LASTRO_EXIGIR_ATESTACAO"] == "true", appAttest = appAttest),
        SpiGateway(spi = MockSpi(spiLog)),
    )
    require(p12.isFile) { "keystore TLS não encontrado em $p12: rode mobile/poc/preparar_tls.sh" }
    val ks = KeyStore.getInstance("PKCS12").apply { p12.inputStream().use { load(it, password) } }

    embeddedServer(Netty, applicationEnvironment(), configure = {
        sslConnector(ks, "servidor", { password }, { password }) {
            port = httpsPort
            host = "0.0.0.0"
        }
        env["LASTRO_HTTP_PORTA"]?.let { p -> connector { port = p.toInt(); host = "127.0.0.1" } }
    }) { lastroBackend(state) }.start(wait = true)
}
