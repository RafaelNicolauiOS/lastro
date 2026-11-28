package dev.lastro.sdk

/** Entry points for Swift: Kotlin default arguments and Clock are not visible from Swift. */
object LastroIos {
    fun client(config: LastroConfig, vault: KeyVault): LastroClient =
        LastroClient(config, vault, pinnedEngine(PinningConfig(config.pins, trustOnlyPins = true)))

    /** Lab only: client whose TLS can be intercepted, to show that the signature still protects the body. */
    fun clientWithoutPinning(config: LastroConfig, vault: KeyVault): LastroClient =
        LastroClient(config, vault, pinnedEngine(PinningConfig(config.pins, disabledForLab = true)))

    fun evidence(provider: String, objectBase64: String?, keyId: String?, challenge: String): AttestationEvidence =
        AttestationEvidence(provider, objectBase64, keyId, challenge)

    fun manifestJson(config: LastroConfig, generatedAt: String): String = SecurityManifest.from(config, generatedAt).toJson()

    fun config(
        app: String,
        appVersion: String,
        baseUrl: String,
        pins: List<String>,
        pinnedDomains: List<String>,
        minimumKeyStorage: KeyStorage,
        attestation: AttestationProvider,
    ): LastroConfig = LastroConfig(app, "ios", appVersion, baseUrl, pins, pinnedDomains, minimumKeyStorage, attestation)

    fun spkiPin(spki: ByteArray): String = SpkiPin.of(spki)
}
