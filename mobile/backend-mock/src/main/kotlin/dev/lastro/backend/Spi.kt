package dev.lastro.backend

import dev.lastro.sdk.PixTransfer
import dev.lastro.sdk.sha256
import dev.lastro.sdk.toHex
import java.io.File
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.Signature
import java.security.spec.ECGenParameterSpec
import java.time.Instant
import java.util.concurrent.atomic.AtomicLong

/** Simplified SPI message (inspired by pacs.008). */
data class SpiMessage(
    val endToEndId: String,
    val destinationKey: String,
    val amountCents: Long,
    val transactionHash: String,
    val traceId: String,
) {
    fun bytes(): ByteArray = "pacs008|$endToEndId|$destinationKey|$amountCents|$transactionHash|$traceId".encodeToByteArray()
}

class IntegrityViolation(message: String) : Exception(message)

/**
 * Builds and signs the SPI message. Before signing it re-validates, end to end, that the message
 * matches the transaction the device signed (CMN 4.893 / BCB 85, art. 3º-A, I, e). The institution
 * key stays inside [Hsm]: neither the message builder nor any provider can read it (art. 3º-A, I, f).
 */
class SpiGateway(
    private val hsm: Hsm = Hsm(),
    private val spi: MockSpi,
    /** Test hook that simulates a bug or attack between receiving the transfer and signing the message. */
    private val tamper: (SpiMessage) -> SpiMessage = { it },
) {
    private val seq = AtomicLong(0)

    fun submit(transfer: PixTransfer, canonicalBody: String, traceId: String): String {
        val hash = sha256(canonicalBody.encodeToByteArray()).toHex()
        val e2e = "E00000000" + Instant.now().epochSecond + "%06d".format(seq.incrementAndGet() % 1_000_000)
        val message = tamper(SpiMessage(e2e, transfer.destinationKey, transfer.amountCents, hash, traceId))
        verifyIntegrity(message, transfer, canonicalBody, traceId)
        spi.receive(message, hsm.sign(message.bytes()), hsm)
        return message.endToEndId
    }

    private fun verifyIntegrity(m: SpiMessage, t: PixTransfer, canonicalBody: String, traceId: String) {
        val problems = buildList {
            if (m.amountCents != t.amountCents) add("valor")
            if (m.destinationKey != t.destinationKey) add("chave_destino")
            if (m.traceId != traceId) add("trace_id")
            if (m.transactionHash != sha256(canonicalBody.encodeToByteArray()).toHex()) add("hash")
        }
        if (problems.isNotEmpty()) throw IntegrityViolation("mensagem SPI diverge da transação assinada: ${problems.joinToString()}")
    }
}

/** Simulated HSM: the private key never leaves this class. */
class Hsm {
    private val pair: KeyPair = KeyPairGenerator.getInstance("EC").apply { initialize(ECGenParameterSpec("secp256r1")) }.generateKeyPair()

    fun sign(data: ByteArray): ByteArray =
        Signature.getInstance("SHA256withECDSA").apply { initSign(pair.private); update(data) }.sign()

    fun verify(data: ByteArray, signature: ByteArray): Boolean =
        Signature.getInstance("SHA256withECDSA").apply { initVerify(pair.public); update(data) }.verify(signature)
}

/** Mock SPI: checks the institution signature and writes one line per message, keyed by trace id. */
class MockSpi(private val logFile: File) {
    init {
        logFile.parentFile?.mkdirs()
    }

    @Synchronized
    fun receive(message: SpiMessage, signature: ByteArray, hsm: Hsm) {
        val ok = hsm.verify(message.bytes(), signature)
        val status = if (ok) "ACSC" else "RJCT"
        logFile.appendText(
            "${Instant.now()} mock-spi trace_id=${message.traceId} e2e=${message.endToEndId} " +
                "chave_destino=${message.destinationKey} valor_centavos=${message.amountCents} " +
                "hash=${message.transactionHash.take(16)} assinatura_instituicao=${if (ok) "valida" else "invalida"} status=$status\n",
        )
        check(ok) { "mock SPI rejeitou a assinatura da instituição" }
    }
}
