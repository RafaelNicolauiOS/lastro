package dev.lastro.sdk

/** Where the signing key lives. Values match schema/mobile-manifest.schema.json. */
enum class KeyStorage(val manifestValue: String, val hardware: Boolean) {
    SECURE_ENCLAVE("secure_enclave", true),
    STRONGBOX("strongbox", true),
    TEE("tee", true),
    SOFTWARE("software", false),
}

/** Result of trying to read the private key material. For a compliant key this always fails. */
data class ExportAttempt(val exported: Boolean, val detail: String)

/**
 * A device-bound P-256 signing key. Implementations: AndroidKeyStore (Android),
 * Secure Enclave in Swift (iOS) and an in-memory key for JVM tests only.
 */
interface DeviceKey {
    val alias: String
    val storage: KeyStorage

    /** X.509 SubjectPublicKeyInfo (DER) of the public key. */
    fun publicKeySpki(): ByteArray

    /** ECDSA P-256 / SHA-256 signature in DER, or null if the platform refused to sign. */
    fun sign(data: ByteArray): ByteArray?

    /** Tries to read the private key bytes. Used by the POC to prove the key cannot leave the device. */
    fun tryExportPrivateKey(): ExportAttempt
}

interface KeyVault {
    /** Returns the existing key for [alias] or creates one. Must fail rather than fall back to software. */
    fun getOrCreate(alias: String): DeviceKey
}

class HardwareKeyUnavailableException(message: String) : RuntimeException(message)

class SigningFailedException(message: String) : RuntimeException(message)
