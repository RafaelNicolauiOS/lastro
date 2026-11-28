package dev.lastro.backend

import dev.lastro.sdk.sha256
import java.security.interfaces.ECPublicKey
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

class AppAttestTest {
    private val appId = "ABCDE12345.example.bancolab"
    private val rootKey = TestPki.ecKey()
    private val root = TestPki.cert("CN=Raiz de Teste App Attest (FICTICIA)", rootKey, ca = true)
    private val interKey = TestPki.ecKey()
    private val inter = TestPki.cert("CN=Intermediaria de Teste", interKey, issuer = "CN=Raiz de Teste App Attest (FICTICIA)" to rootKey, ca = true)

    private data class Sample(val obj: ByteArray, val clientData: ByteArray, val keyId: ByteArray)

    private fun sample(
        clientData: ByteArray = "desafio".encodeToByteArray(),
        rpId: String = appId,
        aaguid: ByteArray = AppAttestVerifier.AAGUID_DEV,
        counter: Int = 0,
        nonceOverride: ByteArray? = null,
    ): Sample {
        val credKey = TestPki.ecKey()
        val keyId = sha256(AppAttestVerifier.uncompressedPoint(credKey.public as ECPublicKey))
        val authData = sha256(rpId.encodeToByteArray()) + byteArrayOf(0x40) +
            byteArrayOf(0, 0, 0, counter.toByte()) + aaguid + byteArrayOf(0, 32) + keyId
        val nonce = nonceOverride ?: sha256(authData + sha256(clientData))
        val cred = TestPki.cert("CN=credencial", credKey, issuer = "CN=Intermediaria de Teste" to interKey, nonce = nonce)
        val obj = CborOut.encode(
            mapOf(
                "fmt" to "apple-appattest",
                "attStmt" to mapOf("x5c" to listOf(cred.encoded, inter.encoded), "receipt" to ByteArray(4)),
                "authData" to authData,
            ),
        )
        return Sample(obj, clientData, keyId)
    }

    private val verifier = AppAttestVerifier(appId, root)

    @Test
    fun atestacaoValidaEmDesenvolvimento() {
        val s = sample()
        assertEquals("desenvolvimento", verifier.verify(s.obj, s.clientData, s.keyId).environment)
    }

    @Test
    fun atestacaoDeProducao() {
        val s = sample(aaguid = AppAttestVerifier.AAGUID_PROD)
        assertEquals("producao", verifier.verify(s.obj, s.clientData, s.keyId).environment)
    }

    @Test
    fun recusaNonceDeOutroDesafio() {
        val s = sample()
        val e = assertFailsWith<AppAttestVerifier.Failure> { verifier.verify(s.obj, "outro".encodeToByteArray(), s.keyId) }
        assertTrue(e.message!!.contains("nonce"))
    }

    @Test
    fun recusaOutroApp() {
        val s = sample(rpId = "OUTRO.app")
        assertFailsWith<AppAttestVerifier.Failure> { verifier.verify(s.obj, s.clientData, s.keyId) }
    }

    @Test
    fun recusaKeyIdTrocado() {
        val s = sample()
        assertFailsWith<AppAttestVerifier.Failure> { verifier.verify(s.obj, s.clientData, ByteArray(32)) }
    }

    @Test
    fun recusaContadorDiferenteDeZero() {
        val s = sample(counter = 1)
        assertFailsWith<AppAttestVerifier.Failure> { verifier.verify(s.obj, s.clientData, s.keyId) }
    }

    @Test
    fun recusaCadeiaQueNaoChegaNaRaiz() {
        val s = sample()
        val e = assertFailsWith<AppAttestVerifier.Failure> { AppAttestVerifier(appId).verify(s.obj, s.clientData, s.keyId) }
        assertTrue(e.message!!.contains("cadeia"))
    }

    @Test
    fun raizRealDaAppleEstaEmbutida() {
        assertTrue(AppAttestVerifier.appleRoot().subjectX500Principal.name.contains("Apple App Attestation Root CA"))
    }

    @Test
    fun cborRecusaLixo() {
        assertFailsWith<Exception> { verifier.verify(byteArrayOf(0x1f), ByteArray(0), ByteArray(0)) }
    }
}
