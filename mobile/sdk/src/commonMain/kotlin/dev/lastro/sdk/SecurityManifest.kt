package dev.lastro.sdk

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

const val SDK_VERSION = "0.1.0"

/** Security manifest consumed by the Lastro core (schema/mobile-manifest.schema.json, control INTEG-MOB-01). */
@Serializable
data class SecurityManifest(
    @SerialName("formato") val format: String = "lastro-mobile-manifest/1",
    @SerialName("app") val app: String,
    @SerialName("plataforma") val platform: String,
    @SerialName("versao_app") val appVersion: String,
    @SerialName("versao_sdk") val sdkVersion: String,
    @SerialName("gerado_em") val generatedAt: String,
    @SerialName("assinatura_transacao") val signing: Signing,
    @SerialName("pinning") val pinning: Pinning,
    @SerialName("trace_id") val traceId: Trace,
    @SerialName("atestacao") val attestation: Attestation,
) {
    @Serializable
    data class Signing(
        @SerialName("habilitada") val enabled: Boolean,
        @SerialName("algoritmo") val algorithm: String,
        @SerialName("armazenamento_chave") val keyStorage: String,
        @SerialName("exportavel") val exportable: Boolean,
    )

    @Serializable
    data class Pinning(
        @SerialName("habilitado") val enabled: Boolean,
        @SerialName("pins") val pins: List<String>,
        @SerialName("dominios") val domains: List<String>,
    )

    @Serializable
    data class Trace(
        @SerialName("habilitado") val enabled: Boolean,
        @SerialName("cabecalho") val header: String,
    )

    @Serializable
    data class Attestation(
        @SerialName("habilitada") val enabled: Boolean,
        @SerialName("provedor") val provider: String,
    )

    fun toJson(): String = json.encodeToString(serializer(), this)

    companion object {
        private val json = Json { prettyPrint = true; encodeDefaults = true }

        /**
         * Builds the manifest from the app configuration. Key storage is the minimum the SDK enforces;
         * private keys are never exportable because every [KeyVault] creates non-extractable keys.
         */
        fun from(config: LastroConfig, generatedAt: String): SecurityManifest = SecurityManifest(
            app = config.app,
            platform = config.platform,
            appVersion = config.appVersion,
            sdkVersion = SDK_VERSION,
            generatedAt = generatedAt,
            signing = Signing(true, config.signingAlgorithm, config.minimumKeyStorage.manifestValue, false),
            pinning = Pinning(config.pins.isNotEmpty(), config.pins, config.pinnedDomains),
            traceId = Trace(true, config.traceHeader),
            attestation = Attestation(config.attestation != AttestationProvider.NONE, config.attestation.manifestValue),
        )
    }
}
