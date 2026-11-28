package dev.lastro.backend

import dev.lastro.sdk.ApiError
import dev.lastro.sdk.Base64Url
import dev.lastro.sdk.Canonical
import dev.lastro.sdk.DeviceRegistration
import dev.lastro.sdk.Headers
import dev.lastro.sdk.PixAccepted
import dev.lastro.sdk.PixTransfer
import dev.lastro.sdk.TraceId
import dev.lastro.sdk.sha256
import dev.lastro.sdk.toHex
import io.ktor.http.HttpStatusCode
import io.ktor.serialization.kotlinx.json.json
import io.ktor.server.application.Application
import io.ktor.server.application.ApplicationCall
import io.ktor.server.application.install
import io.ktor.server.plugins.contentnegotiation.ContentNegotiation
import io.ktor.server.plugins.statuspages.StatusPages
import io.ktor.server.request.receiveText
import io.ktor.server.response.respond
import io.ktor.server.routing.get
import io.ktor.server.routing.post
import io.ktor.server.routing.routing
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.decodeFromJsonElement
import org.slf4j.LoggerFactory
import java.security.KeyFactory
import java.security.SecureRandom
import java.security.Signature
import java.security.interfaces.ECPublicKey
import java.security.spec.X509EncodedKeySpec
import java.time.Duration
import java.time.Instant
import java.util.concurrent.ConcurrentHashMap

@Serializable
data class Challenge(val desafio: String)

@Serializable
data class Registered(val dispositivo_id: String, val atestacao: String, val ambiente_atestacao: String? = null)

data class BackendConfig(
    /** Lab: accept devices without verifiable attestation (simulator, emulator without Play). */
    val requireAttestation: Boolean = false,
    val maxClockSkew: Duration = Duration.ofMinutes(5),
    val appAttest: AppAttestVerifier? = null,
)

class ApiException(val status: HttpStatusCode, val code: String, message: String) : Exception(message)

class BackendState(
    val config: BackendConfig,
    val gateway: SpiGateway,
    val clock: () -> Instant = Instant::now,
) {
    val devices = ConcurrentHashMap<String, ECPublicKey>()
    val challenges = ConcurrentHashMap<String, Instant>()
    val nonces = ConcurrentHashMap.newKeySet<String>()
}

private val log = LoggerFactory.getLogger("lastro.backend")
private val json = Json { ignoreUnknownKeys = false }
private val random = SecureRandom()

fun Application.lastroBackend(state: BackendState) {
    install(ContentNegotiation) { json() }
    install(StatusPages) {
        exception<ApiException> { call, e ->
            call.respond(e.status, ApiError(e.code, e.message ?: e.code, call.request.headers[Headers.TRACE_ID]))
        }
        exception<IntegrityViolation> { call, e ->
            log.error("trace_id={} INTEGRIDADE VIOLADA antes da assinatura SPI: {}", call.request.headers[Headers.TRACE_ID], e.message)
            call.respond(HttpStatusCode.InternalServerError, ApiError("integridade_violada", e.message ?: "", call.request.headers[Headers.TRACE_ID]))
        }
    }
    routing {
        get("/saude") { call.respond(mapOf("status" to "ok")) }

        post("/v1/desafios") {
            val c = ByteArray(32).also(random::nextBytes).let(Base64Url::std)
            state.challenges[c] = state.clock()
            call.respond(Challenge(c))
        }

        post("/v1/dispositivos") {
            val reg = decode<DeviceRegistration>(call.receiveText())
            val challenge = reg.attestation.challenge
            val issued = challenge?.let { state.challenges.remove(it) } ?: throw ApiException(HttpStatusCode.BadRequest, "desafio_invalido", "desafio ausente, usado ou desconhecido")
            if (Duration.between(issued, state.clock()) > Duration.ofMinutes(5)) throw ApiException(HttpStatusCode.BadRequest, "desafio_expirado", "desafio expirado")
            val spki = runCatching { Base64Url.decodeStd(reg.publicKeySpkiBase64) }.getOrNull() ?: throw ApiException(HttpStatusCode.BadRequest, "chave_invalida", "chave pública não é base64")
            val pub = runCatching { KeyFactory.getInstance("EC").generatePublic(X509EncodedKeySpec(spki)) as ECPublicKey }
                .getOrElse { throw ApiException(HttpStatusCode.BadRequest, "chave_invalida", "chave pública não é EC P-256 (SPKI)") }
            val expectedId = "disp-" + sha256(spki).toHex().take(24)
            if (reg.deviceId != expectedId) throw ApiException(HttpStatusCode.BadRequest, "dispositivo_invalido", "id do dispositivo não deriva da chave")

            val (status, env) = verifyAttestation(state.config, reg, spki)
            state.devices[reg.deviceId] = pub
            log.info("dispositivo registrado id={} plataforma={} chave={} atestacao={}", reg.deviceId, reg.platform, reg.keyStorage, status)
            call.respond(HttpStatusCode.Created, Registered(reg.deviceId, status, env))
        }

        post("/v1/pix/transferencias") {
            val trace = call.request.headers[Headers.TRACE_ID]
            if (!TraceId.isValid(trace)) throw ApiException(HttpStatusCode.BadRequest, "trace_id_invalido", "cabeçalho ${Headers.TRACE_ID} ausente ou inválido")
            trace!!
            val deviceId = call.request.headers[Headers.DEVICE]
            val pub = deviceId?.let { state.devices[it] } ?: throw ApiException(HttpStatusCode.Unauthorized, "dispositivo_desconhecido", "dispositivo não registrado")
            val sig = call.request.headers[Headers.SIGNATURE]?.let { runCatching { Base64Url.decodeStd(it) }.getOrNull() }
                ?: throw ApiException(HttpStatusCode.Unauthorized, "assinatura_ausente", "cabeçalho ${Headers.SIGNATURE} ausente")
            val text = call.receiveText()
            val body = runCatching { json.parseToJsonElement(text) as JsonObject }.getOrElse { throw ApiException(HttpStatusCode.BadRequest, "corpo_invalido", "corpo não é um objeto JSON") }

            val valid = runCatching {
                Signature.getInstance("SHA256withECDSA").apply { initVerify(pub); update(Canonical.signingBytes(body)) }.verify(sig)
            }.getOrDefault(false)
            if (!valid) {
                log.warn("trace_id={} dispositivo={} ASSINATURA NÃO CONFERE: corpo alterado depois de assinado no aparelho", trace, deviceId)
                throw ApiException(HttpStatusCode.Unauthorized, "assinatura_invalida", "a assinatura não confere com o corpo recebido; a transação foi rejeitada")
            }
            val transfer = runCatching { json.decodeFromJsonElement<PixTransfer>(body) }.getOrElse { throw ApiException(HttpStatusCode.BadRequest, "corpo_invalido", "campos da transferência inválidos") }
            if (transfer.amountCents <= 0) throw ApiException(HttpStatusCode.BadRequest, "valor_invalido", "valor deve ser positivo")
            val created = runCatching { Instant.parse(transfer.createdAt) }.getOrElse { throw ApiException(HttpStatusCode.BadRequest, "corpo_invalido", "criada_em inválida") }
            if (Duration.between(created, state.clock()).abs() > state.config.maxClockSkew) throw ApiException(HttpStatusCode.BadRequest, "transacao_expirada", "criada_em fora da janela permitida")
            if (!state.nonces.add("$deviceId:${transfer.nonce}")) throw ApiException(HttpStatusCode.Conflict, "replay", "nonce já usado: possível repetição")

            log.info("trace_id={} dispositivo={} assinatura válida, valor_centavos={}", trace, deviceId, transfer.amountCents)
            val e2e = state.gateway.submit(transfer, Canonical.encode(body), trace)
            call.respond(HttpStatusCode.Created, PixAccepted(e2e, trace, "ACSC"))
        }
    }
}

private inline fun <reified T> decode(text: String): T = runCatching { Json { ignoreUnknownKeys = true }.decodeFromString<T>(text) }
    .getOrElse { throw ApiException(HttpStatusCode.BadRequest, "corpo_invalido", "JSON inválido: ${it.message?.take(120)}") }

private fun verifyAttestation(config: BackendConfig, reg: DeviceRegistration, spki: ByteArray): Pair<String, String?> {
    val att = reg.attestation
    val unverified = {
        if (config.requireAttestation) throw ApiException(HttpStatusCode.Forbidden, "atestacao_exigida", "atestação verificável é obrigatória")
        "nao_verificada" to null
    }
    return when (att.provider) {
        "app_attest" -> {
            val verifier = config.appAttest ?: return unverified()
            val obj = att.objectBase64 ?: return unverified()
            val keyId = att.keyId?.let(Base64Url::decodeStd) ?: throw ApiException(HttpStatusCode.BadRequest, "atestacao_invalida", "key_id ausente")
            // clientData amarra a atestação ao desafio E à chave de assinatura de transações.
            val clientData = att.challenge!!.encodeToByteArray() + spki
            try {
                "verificada" to verifier.verify(Base64Url.decodeStd(obj), clientData, keyId).environment
            } catch (e: AppAttestVerifier.Failure) {
                throw ApiException(HttpStatusCode.Forbidden, "atestacao_recusada", e.message ?: "App Attest inválido")
            }
        }
        // Verificar o token do Play Integrity exige chamar a API do Google com um projeto Cloud.
        "play_integrity", "nenhum" -> unverified()
        else -> throw ApiException(HttpStatusCode.BadRequest, "atestacao_invalida", "provedor desconhecido: ${att.provider}")
    }
}
