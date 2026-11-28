package dev.lastro.sdk

import io.ktor.client.engine.HttpClientEngine

/** SHA-256 from the platform crypto library. */
expect fun sha256(data: ByteArray): ByteArray

/**
 * HTTP engine that accepts the server only if a certificate in its chain has a pinned SPKI hash.
 * [trustOnlyPins] = the pin is the trust anchor (lab self-signed server); otherwise the normal
 * CA validation also has to pass.
 */
expect fun pinnedEngine(pinning: PinningConfig): HttpClientEngine

data class PinningConfig(
    val pins: List<String>,
    val trustOnlyPins: Boolean = false,
    /** Lab only: disables pinning to show that the signature still protects the payload. */
    val disabledForLab: Boolean = false,
)

object SpkiPin {
    private const val PREFIX = "sha256/"

    fun of(spkiDer: ByteArray): String = PREFIX + Base64Url.std(sha256(spkiDer))

    fun matches(spkiDer: ByteArray, pins: Collection<String>): Boolean = of(spkiDer) in pins
}
