package dev.lastro.sdk

import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.engine.darwin.Darwin
import kotlinx.cinterop.UByteVar
import kotlinx.cinterop.addressOf
import kotlinx.cinterop.convert
import kotlinx.cinterop.reinterpret
import kotlinx.cinterop.usePinned
import platform.CoreCrypto.CC_SHA256
import platform.CoreCrypto.CC_SHA256_DIGEST_LENGTH
import platform.CoreFoundation.CFArrayGetCount
import platform.CoreFoundation.CFArrayGetValueAtIndex
import platform.CoreFoundation.CFRelease
import platform.Foundation.CFBridgingRelease
import platform.Foundation.NSData
import platform.Foundation.NSURLAuthenticationMethodServerTrust
import platform.Foundation.NSURLCredential
import platform.Foundation.NSURLSessionAuthChallengeCancelAuthenticationChallenge
import platform.Foundation.NSURLSessionAuthChallengePerformDefaultHandling
import platform.Foundation.NSURLSessionAuthChallengeUseCredential
import platform.Foundation.create
import platform.Foundation.credentialForTrust
import platform.Foundation.serverTrust
import platform.Security.SecCertificateCopyKey
import platform.Security.SecCertificateRef
import platform.Security.SecKeyCopyExternalRepresentation
import platform.Security.SecTrustCopyCertificateChain
import platform.Security.SecTrustEvaluateWithError
import platform.posix.memcpy

actual fun sha256(data: ByteArray): ByteArray {
    val out = ByteArray(CC_SHA256_DIGEST_LENGTH)
    data.usePinned { src ->
        out.usePinned { dst ->
            CC_SHA256(
                if (data.isEmpty()) null else src.addressOf(0),
                data.size.convert(),
                dst.addressOf(0).reinterpret<UByteVar>(),
            )
        }
    }
    return out
}

fun nsDataFromByteArray(bytes: ByteArray): NSData = bytes.usePinned {
    NSData.create(bytes = if (bytes.isEmpty()) null else it.addressOf(0), length = bytes.size.convert())
}

fun byteArrayFromNSData(data: NSData): ByteArray {
    val out = ByteArray(data.length.toInt())
    if (out.isNotEmpty()) out.usePinned { memcpy(it.addressOf(0), data.bytes, data.length) }
    return out
}

// DER prefixes that turn a raw public key (SecKeyCopyExternalRepresentation) into SubjectPublicKeyInfo.
private val EC_P256_SPKI_PREFIX = hex("3059301306072a8648ce3d020106082a8648ce3d030107034200")
private val RSA_2048_SPKI_PREFIX = hex("30820122300d06092a864886f70d01010105000382010f00")

private fun hex(s: String): ByteArray = s.chunked(2).map { it.toInt(16).toByte() }.toByteArray()

/** SPKI (DER) of a certificate's public key, for EC P-256 and RSA 2048 keys. */
fun spkiOf(cert: SecCertificateRef): ByteArray? {
    val key = SecCertificateCopyKey(cert) ?: return null
    try {
        val raw = SecKeyCopyExternalRepresentation(key, null) ?: return null
        val bytes = byteArrayFromNSData(CFBridgingRelease(raw) as NSData)
        return when {
            bytes.size == 65 && bytes[0] == 0x04.toByte() -> EC_P256_SPKI_PREFIX + bytes
            bytes.size == 270 -> RSA_2048_SPKI_PREFIX + bytes
            else -> null
        }
    } finally {
        CFRelease(key)
    }
}

actual fun pinnedEngine(pinning: PinningConfig): HttpClientEngine = Darwin.create {
    val pins = pinning.pins.toSet()
    handleChallenge { _, _, challenge, completion ->
        val space = challenge.protectionSpace
        val trust = space.serverTrust
        if (space.authenticationMethod != NSURLAuthenticationMethodServerTrust || trust == null) {
            completion(NSURLSessionAuthChallengePerformDefaultHandling, null)
            return@handleChallenge
        }
        val caOk = SecTrustEvaluateWithError(trust, null)
        if (pinning.disabledForLab) {
            completion(if (caOk) NSURLSessionAuthChallengePerformDefaultHandling else NSURLSessionAuthChallengeCancelAuthenticationChallenge, null)
            return@handleChallenge
        }
        val chain = SecTrustCopyCertificateChain(trust)
        var pinned = false
        if (chain != null) {
            val count = CFArrayGetCount(chain)
            for (i in 0 until count) {
                val cert: SecCertificateRef = CFArrayGetValueAtIndex(chain, i)!!.reinterpret()
                if (spkiOf(cert)?.let { SpkiPin.matches(it, pins) } == true) pinned = true
            }
            CFRelease(chain)
        }
        if ((caOk || pinning.trustOnlyPins) && pinned) {
            completion(NSURLSessionAuthChallengeUseCredential, NSURLCredential.credentialForTrust(trust))
        } else {
            completion(NSURLSessionAuthChallengeCancelAuthenticationChallenge, null)
        }
    }
}
