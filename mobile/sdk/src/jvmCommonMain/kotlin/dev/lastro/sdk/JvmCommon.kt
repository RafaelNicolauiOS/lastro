package dev.lastro.sdk

import java.security.KeyStore
import java.security.MessageDigest
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import javax.net.ssl.SSLContext
import javax.net.ssl.TrustManagerFactory
import javax.net.ssl.X509TrustManager

actual fun sha256(data: ByteArray): ByteArray = MessageDigest.getInstance("SHA-256").digest(data)

/**
 * Trust manager that requires an SPKI pin match. With [delegate] the normal CA validation runs
 * first; without it the pin itself is the trust anchor (lab self-signed server).
 */
class PinningTrustManager(
    private val pins: Set<String>,
    private val delegate: X509TrustManager?,
) : X509TrustManager {
    override fun checkClientTrusted(chain: Array<X509Certificate>, authType: String) =
        throw CertificateException("autenticação de cliente não suportada")

    override fun checkServerTrusted(chain: Array<X509Certificate>, authType: String) {
        delegate?.checkServerTrusted(chain, authType)
        if (chain.isEmpty()) throw CertificateException("cadeia vazia")
        chain.first().checkValidity()
        val seen = chain.map { SpkiPin.of(it.publicKey.encoded) }
        if (seen.none { it in pins }) {
            throw CertificateException("certificate pinning: nenhum pin confere (recebido ${seen.first()})")
        }
    }

    override fun getAcceptedIssuers(): Array<X509Certificate> = delegate?.acceptedIssuers ?: emptyArray()
}

/** Trust manager for the lab only: plain CA validation (system store plus optional extra CAs). */
fun caTrustManager(extraCas: List<X509Certificate> = emptyList()): X509TrustManager {
    val tmf = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm())
    if (extraCas.isEmpty()) {
        tmf.init(null as KeyStore?)
    } else {
        val ks = KeyStore.getInstance(KeyStore.getDefaultType()).apply { load(null, null) }
        extraCas.forEachIndexed { i, c -> ks.setCertificateEntry("ca-$i", c) }
        tmf.init(ks)
    }
    return tmf.trustManagers.filterIsInstance<X509TrustManager>().first()
}

fun trustManagerFor(pinning: PinningConfig, extraCas: List<X509Certificate> = emptyList()): X509TrustManager =
    when {
        pinning.disabledForLab -> caTrustManager(extraCas)
        pinning.trustOnlyPins -> PinningTrustManager(pinning.pins.toSet(), null)
        else -> PinningTrustManager(pinning.pins.toSet(), caTrustManager(extraCas))
    }

fun sslContextFor(tm: X509TrustManager): SSLContext =
    SSLContext.getInstance("TLS").apply { init(null, arrayOf(tm), null) }
