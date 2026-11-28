package dev.lastro.sdk

enum class AttestationProvider(val manifestValue: String) {
    APP_ATTEST("app_attest"),
    PLAY_INTEGRITY("play_integrity"),
    NONE("nenhum"),
}

/**
 * Security configuration of an app that uses the SDK. The manifest is generated from this object,
 * so what the manifest declares is exactly what the SDK enforces at runtime.
 */
data class LastroConfig(
    val app: String,
    val platform: String,
    val appVersion: String,
    val baseUrl: String,
    val pins: List<String>,
    val pinnedDomains: List<String>,
    /** Weakest key storage the SDK accepts. Anything weaker makes the SDK refuse to sign. */
    val minimumKeyStorage: KeyStorage,
    val attestation: AttestationProvider,
    val traceHeader: String = Headers.TRACE_ID,
    val signingAlgorithm: String = "ES256",
) {
    init {
        require(platform == "ios" || platform == "android" || platform == "jvm") { "plataforma inválida: $platform" }
        require(pins.all { it.startsWith("sha256/") }) { "pins devem ter o formato sha256/<base64>" }
    }
}

/** Attestation of the device key, done once at registration. */
interface DeviceAttester {
    val provider: AttestationProvider

    /** Produces platform evidence bound to [key] and [challenge]. */
    suspend fun attest(key: DeviceKey, challenge: String): AttestationEvidence
}

object NoAttestation : DeviceAttester {
    override val provider = AttestationProvider.NONE

    override suspend fun attest(key: DeviceKey, challenge: String) =
        AttestationEvidence(provider = provider.manifestValue, challenge = challenge)
}
