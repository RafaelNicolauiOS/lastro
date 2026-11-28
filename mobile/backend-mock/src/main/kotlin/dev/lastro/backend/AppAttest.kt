package dev.lastro.backend

import dev.lastro.sdk.sha256
import java.io.ByteArrayInputStream
import java.security.cert.CertPathValidator
import java.security.cert.CertificateFactory
import java.security.cert.PKIXParameters
import java.security.cert.TrustAnchor
import java.security.cert.X509Certificate
import java.security.interfaces.ECPublicKey
import java.util.Date

/**
 * Server-side verification of an Apple App Attest attestation object, following
 * "Validating apps that connect to your server" (Apple Developer Documentation).
 *
 * [appId] is "<TEAM_ID>.<bundle id>". [root] defaults to the Apple App Attestation Root CA; tests
 * inject a synthetic root.
 */
class AppAttestVerifier(
    private val appId: String,
    private val root: X509Certificate = appleRoot(),
    private val allowDevelopmentEnvironment: Boolean = true,
    private val now: () -> Date = { Date() },
) {
    class Failure(message: String) : Exception(message)

    data class Verified(val keyId: ByteArray, val environment: String, val credentialPublicKey: ECPublicKey)

    fun verify(attestationObject: ByteArray, clientData: ByteArray, keyId: ByteArray): Verified {
        @Suppress("UNCHECKED_CAST")
        val obj = Cbor.decode(attestationObject) as? Map<Any?, Any?> ?: throw Failure("objeto de atestação não é um mapa CBOR")
        if (obj["fmt"] != "apple-appattest") throw Failure("formato inesperado: ${obj["fmt"]}")
        @Suppress("UNCHECKED_CAST")
        val stmt = obj["attStmt"] as? Map<Any?, Any?> ?: throw Failure("attStmt ausente")
        val x5c = (stmt["x5c"] as? List<*>)?.map { it as ByteArray } ?: throw Failure("x5c ausente")
        val authData = obj["authData"] as? ByteArray ?: throw Failure("authData ausente")
        if (x5c.size < 2) throw Failure("cadeia x5c incompleta")

        // 1. Cadeia até a raiz de atestação da Apple.
        val cf = CertificateFactory.getInstance("X.509")
        val certs = x5c.map { cf.generateCertificate(ByteArrayInputStream(it)) as X509Certificate }
        val params = PKIXParameters(setOf(TrustAnchor(root, null))).apply {
            isRevocationEnabled = false
            date = now()
        }
        runCatching { CertPathValidator.getInstance("PKIX").validate(cf.generateCertPath(certs), params) }
            .onFailure { throw Failure("cadeia de certificados inválida: ${it.message}") }
        val credCert = certs.first()

        // 2-4. nonce = SHA256(authData || SHA256(clientData)) tem de estar na extensão da Apple.
        val nonce = sha256(authData + sha256(clientData))
        val ext = credCert.getExtensionValue(NONCE_OID) ?: throw Failure("extensão de nonce ausente")
        if (!ext.endsWithSequence(nonce)) throw Failure("nonce não confere: atestação não corresponde a este desafio")

        // 5. keyId = SHA256 da chave pública (ponto X9.62 não comprimido).
        val pub = credCert.publicKey as? ECPublicKey ?: throw Failure("chave do certificado não é EC")
        if (!sha256(uncompressedPoint(pub)).contentEquals(keyId)) throw Failure("keyId não corresponde à chave atestada")

        // 6-9. authData: rpIdHash, contador, AAGUID e credentialId.
        if (authData.size < 55) throw Failure("authData curto demais")
        if (!authData.copyOfRange(0, 32).contentEquals(sha256(appId.encodeToByteArray()))) throw Failure("rpIdHash não é de $appId")
        val counter = authData.copyOfRange(33, 37).fold(0L) { acc, x -> (acc shl 8) or (x.toLong() and 0xff) }
        if (counter != 0L) throw Failure("contador deveria ser 0 na atestação")
        val aaguid = authData.copyOfRange(37, 53)
        val environment = when {
            aaguid.contentEquals(AAGUID_PROD) -> "producao"
            aaguid.contentEquals(AAGUID_DEV) && allowDevelopmentEnvironment -> "desenvolvimento"
            else -> throw Failure("AAGUID inesperado")
        }
        val credIdLen = ((authData[53].toInt() and 0xff) shl 8) or (authData[54].toInt() and 0xff)
        if (authData.size < 55 + credIdLen) throw Failure("authData truncado")
        if (!authData.copyOfRange(55, 55 + credIdLen).contentEquals(keyId)) throw Failure("credentialId difere do keyId")
        return Verified(keyId, environment, pub)
    }

    private fun ByteArray.endsWithSequence(tail: ByteArray): Boolean =
        size >= tail.size && copyOfRange(size - tail.size, size).contentEquals(tail)

    companion object {
        const val NONCE_OID = "1.2.840.113635.100.8.2"
        val AAGUID_DEV = "appattestdevelop".encodeToByteArray()
        val AAGUID_PROD = "appattest".encodeToByteArray() + ByteArray(7)

        fun appleRoot(): X509Certificate {
            val pem = AppAttestVerifier::class.java.getResourceAsStream("/apple-app-attestation-root-ca.pem")
                ?: error("raiz da Apple ausente dos recursos")
            return CertificateFactory.getInstance("X.509").generateCertificate(pem) as X509Certificate
        }

        fun uncompressedPoint(pub: ECPublicKey): ByteArray {
            fun fixed(x: java.math.BigInteger): ByteArray {
                val raw = x.toByteArray().let { if (it.size > 32) it.copyOfRange(it.size - 32, it.size) else it }
                return ByteArray(32 - raw.size) + raw
            }
            return byteArrayOf(0x04) + fixed(pub.w.affineX) + fixed(pub.w.affineY)
        }
    }
}
