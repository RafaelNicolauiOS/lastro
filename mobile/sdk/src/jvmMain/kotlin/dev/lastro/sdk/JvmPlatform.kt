package dev.lastro.sdk

import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.engine.cio.CIO
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.Signature
import java.security.cert.X509Certificate
import java.security.spec.ECGenParameterSpec

actual fun pinnedEngine(pinning: PinningConfig): HttpClientEngine = pinnedEngine(pinning, emptyList())

fun pinnedEngine(pinning: PinningConfig, extraCas: List<X509Certificate>): HttpClientEngine = CIO.create {
    https { trustManager = trustManagerFor(pinning, extraCas) }
}

/**
 * In-memory P-256 key for JVM tests and the lab client. It is NOT hardware-backed: it declares
 * [KeyStorage.SOFTWARE] and refuses export only by policy.
 */
class SoftwareKeyVault : KeyVault {
    private val keys = mutableMapOf<String, SoftwareKey>()

    override fun getOrCreate(alias: String): DeviceKey = keys.getOrPut(alias) {
        val kpg = KeyPairGenerator.getInstance("EC").apply { initialize(ECGenParameterSpec("secp256r1")) }
        SoftwareKey(alias, kpg.generateKeyPair())
    }

    class SoftwareKey(override val alias: String, private val pair: KeyPair) : DeviceKey {
        override val storage = KeyStorage.SOFTWARE

        override fun publicKeySpki(): ByteArray = pair.public.encoded

        override fun sign(data: ByteArray): ByteArray =
            Signature.getInstance("SHA256withECDSA").apply { initSign(pair.private); update(data) }.sign()

        override fun tryExportPrivateKey() = ExportAttempt(false, "chave de software do laboratório: exportação bloqueada por política, não por hardware")
    }
}
