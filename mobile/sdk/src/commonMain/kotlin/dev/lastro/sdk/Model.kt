package dev.lastro.sdk

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

/** Pix transfer as signed on the device. Amounts are integer cents: no floating point in money. */
@Serializable
data class PixTransfer(
    @SerialName("chave_destino") val destinationKey: String,
    @SerialName("valor_centavos") val amountCents: Long,
    @SerialName("descricao") val description: String = "",
    @SerialName("nonce") val nonce: String,
    @SerialName("criada_em") val createdAt: String,
)

@Serializable
data class DeviceRegistration(
    @SerialName("dispositivo_id") val deviceId: String,
    @SerialName("plataforma") val platform: String,
    @SerialName("chave_publica") val publicKeySpkiBase64: String,
    @SerialName("armazenamento_chave") val keyStorage: String,
    @SerialName("atestacao") val attestation: AttestationEvidence,
)

@Serializable
data class AttestationEvidence(
    @SerialName("provedor") val provider: String,
    @SerialName("objeto") val objectBase64: String? = null,
    @SerialName("key_id") val keyId: String? = null,
    @SerialName("desafio") val challenge: String? = null,
)

@Serializable
data class PixAccepted(
    @SerialName("end_to_end_id") val endToEndId: String,
    @SerialName("trace_id") val traceId: String,
    @SerialName("status") val status: String,
)

@Serializable
data class ApiError(
    @SerialName("erro") val code: String,
    @SerialName("mensagem") val message: String,
    @SerialName("trace_id") val traceId: String? = null,
)

object Headers {
    const val TRACE_ID = "X-Trace-Id"
    const val DEVICE = "X-Lastro-Dispositivo"
    const val SIGNATURE = "X-Lastro-Assinatura"
}
