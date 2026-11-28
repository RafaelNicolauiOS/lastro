package dev.lastro.backend

import org.bouncycastle.asn1.ASN1ObjectIdentifier
import org.bouncycastle.asn1.DEROctetString
import org.bouncycastle.asn1.DERSequence
import org.bouncycastle.asn1.DERTaggedObject
import org.bouncycastle.asn1.x500.X500Name
import org.bouncycastle.asn1.x509.BasicConstraints
import org.bouncycastle.asn1.x509.Extension
import org.bouncycastle.asn1.x509.GeneralName
import org.bouncycastle.asn1.x509.GeneralNames
import org.bouncycastle.cert.jcajce.JcaX509CertificateConverter
import org.bouncycastle.cert.jcajce.JcaX509v3CertificateBuilder
import org.bouncycastle.operator.jcajce.JcaContentSignerBuilder
import java.math.BigInteger
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.cert.X509Certificate
import java.security.spec.ECGenParameterSpec
import java.util.Date
import kotlin.random.Random

/** Fictitious PKI for tests (synthetic App Attest chain and TLS certificates). */
object TestPki {
    fun ecKey(): KeyPair = KeyPairGenerator.getInstance("EC").apply { initialize(ECGenParameterSpec("secp256r1")) }.generateKeyPair()

    fun cert(
        subject: String,
        key: KeyPair,
        issuer: Pair<String, KeyPair>? = null,
        ca: Boolean = false,
        nonce: ByteArray? = null,
        sanDns: List<String> = emptyList(),
        notAfter: Date = Date(System.currentTimeMillis() + 86_400_000L),
    ): X509Certificate {
        val (issuerName, issuerKey) = issuer ?: (subject to key)
        val b = JcaX509v3CertificateBuilder(
            X500Name(issuerName), BigInteger(64, java.util.Random(Random.nextLong())),
            Date(System.currentTimeMillis() - 60_000), notAfter, X500Name(subject), key.public,
        )
        if (ca) b.addExtension(Extension.basicConstraints, true, BasicConstraints(0))
        if (nonce != null) {
            val value = DERSequence(DERTaggedObject(true, 1, DEROctetString(nonce)))
            b.addExtension(ASN1ObjectIdentifier(AppAttestVerifier.NONCE_OID), false, value)
        }
        if (sanDns.isNotEmpty()) {
            b.addExtension(Extension.subjectAlternativeName, false, GeneralNames(sanDns.map { GeneralName(GeneralName.dNSName, it) }.toTypedArray()))
        }
        val signer = JcaContentSignerBuilder("SHA256withECDSA").build(issuerKey.private)
        return JcaX509CertificateConverter().getCertificate(b.build(signer))
    }

    fun keyStore(cert: X509Certificate, key: KeyPair, password: CharArray): KeyStore =
        KeyStore.getInstance("PKCS12").apply {
            load(null, null)
            setKeyEntry("servidor", key.private, password, arrayOf(cert))
        }
}

/** Tiny CBOR encoder used to build synthetic attestation objects. */
object CborOut {
    fun encode(v: Any?): ByteArray = when (v) {
        is String -> head(3, v.encodeToByteArray().size.toLong()) + v.encodeToByteArray()
        is ByteArray -> head(2, v.size.toLong()) + v
        is List<*> -> v.fold(head(4, v.size.toLong())) { acc, x -> acc + encode(x) }
        is Map<*, *> -> v.entries.fold(head(5, v.size.toLong())) { acc, (k, x) -> acc + encode(k) + encode(x) }
        is Int -> head(0, v.toLong())
        else -> error("tipo não suportado: $v")
    }

    private fun head(major: Int, len: Long): ByteArray = when {
        len < 24 -> byteArrayOf(((major shl 5) or len.toInt()).toByte())
        len < 256 -> byteArrayOf(((major shl 5) or 24).toByte(), len.toByte())
        else -> byteArrayOf(((major shl 5) or 25).toByte(), (len shr 8).toByte(), len.toByte())
    }
}
