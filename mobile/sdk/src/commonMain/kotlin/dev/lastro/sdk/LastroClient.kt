package dev.lastro.sdk

import io.ktor.client.HttpClient
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.request.header
import io.ktor.client.request.post
import io.ktor.client.request.setBody
import io.ktor.client.statement.bodyAsText
import io.ktor.http.ContentType
import io.ktor.http.contentType
import io.ktor.http.isSuccess
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.encodeToJsonElement
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlin.time.Clock
import kotlin.uuid.Uuid

sealed interface PixResult {
    val traceId: String

    data class Accepted(val body: PixAccepted, override val traceId: String) : PixResult

    data class Rejected(val httpStatus: Int, val error: ApiError, override val traceId: String) : PixResult
}

/**
 * Client used by the Banco Lab apps. Every transfer is signed on the device and carries a trace id
 * created at the tap, so it can be followed from the app to the mock SPI log.
 */
class LastroClient(
    private val config: LastroConfig,
    private val vault: KeyVault,
    engine: HttpClientEngine,
    private val attester: DeviceAttester = NoAttestation,
    private val keyAlias: String = "lastro-transacoes",
    private val clock: Clock = Clock.System,
) {
    private val http = HttpClient(engine) { expectSuccess = false }
    private val json = Json { ignoreUnknownKeys = true; encodeDefaults = true }

    val key: DeviceKey by lazy {
        vault.getOrCreate(keyAlias).also {
            if (it.storage.ordinal > config.minimumKeyStorage.ordinal) {
                throw HardwareKeyUnavailableException(
                    "chave em ${it.storage.manifestValue}, abaixo do mínimo ${config.minimumKeyStorage.manifestValue}",
                )
            }
        }
    }

    val deviceId: String by lazy { "disp-" + sha256(key.publicKeySpki()).toHex().take(24) }

    /** Key check that Swift can catch (Kotlin property getters cannot declare exceptions). */
    @Throws(HardwareKeyUnavailableException::class)
    fun requireKey(): DeviceKey = key

    @Throws(Exception::class)
    suspend fun requestChallenge(): String {
        val challengeResp = http.post("${config.baseUrl}/v1/desafios")
        return json.parseToJsonElement(challengeResp.bodyAsText()).jsonObject["desafio"]!!.jsonPrimitive.content
    }

    suspend fun registerDevice(): Result<String> = runCatching {
        val challenge = requestChallenge()
        registerWithEvidence(attester.attest(key, challenge))
    }

    /** Registration with attestation produced outside Kotlin (iOS App Attest in Swift). */
    @Throws(Exception::class)
    suspend fun registerWithEvidence(evidence: AttestationEvidence): String {
        val reg = DeviceRegistration(
            deviceId = deviceId,
            platform = config.platform,
            publicKeySpkiBase64 = Base64Url.std(key.publicKeySpki()),
            keyStorage = key.storage.manifestValue,
            attestation = evidence,
        )
        val resp = http.post("${config.baseUrl}/v1/dispositivos") {
            contentType(ContentType.Application.Json)
            setBody(json.encodeToString(DeviceRegistration.serializer(), reg))
        }
        check(resp.status.isSuccess()) { "registro recusado (${resp.status.value}): ${resp.bodyAsText()}" }
        return deviceId
    }

    /** Builds the signed request body. Exposed for tests and for the POC scripts. */
    @Throws(SigningFailedException::class)
    fun buildSignedTransfer(destinationKey: String, amountCents: Long, description: String): SignedTransfer {
        val transfer = PixTransfer(destinationKey, amountCents, description, Uuid.random().toHexString(), clock.now().toString())
        val body: JsonObject = json.encodeToJsonElement(transfer).jsonObject
        val signature = key.sign(Canonical.signingBytes(body)) ?: throw SigningFailedException("o dispositivo recusou a assinatura")
        return SignedTransfer(Canonical.encode(body), Base64Url.std(signature), TraceId.new())
    }

    @Throws(Exception::class)
    suspend fun sendPix(destinationKey: String, amountCents: Long, description: String = ""): PixResult {
        val signed = buildSignedTransfer(destinationKey, amountCents, description)
        val resp = http.post("${config.baseUrl}/v1/pix/transferencias") {
            header(config.traceHeader, signed.traceId)
            header(Headers.DEVICE, deviceId)
            header(Headers.SIGNATURE, signed.signatureBase64)
            contentType(ContentType.Application.Json)
            setBody(signed.body)
        }
        val text = resp.bodyAsText()
        return if (resp.status.isSuccess()) {
            PixResult.Accepted(json.decodeFromString(PixAccepted.serializer(), text), signed.traceId)
        } else {
            val err = runCatching { json.decodeFromString(ApiError.serializer(), text) }
                .getOrElse { ApiError("http_${resp.status.value}", text.take(200)) }
            PixResult.Rejected(resp.status.value, err, signed.traceId)
        }
    }

    fun close() = http.close()
}

data class SignedTransfer(val body: String, val signatureBase64: String, val traceId: String)
