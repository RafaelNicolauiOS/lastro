package dev.lastro.sdk

import java.security.KeyFactory
import java.security.Signature
import java.security.spec.X509EncodedKeySpec
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class JvmCryptoTest {
    @Test
    fun assinaturaEcdsaVerificaComChavePublicaSpki() {
        val key = SoftwareKeyVault().getOrCreate("t")
        val data = "lastro".encodeToByteArray()
        val pub = KeyFactory.getInstance("EC").generatePublic(X509EncodedKeySpec(key.publicKeySpki()))
        val ok = Signature.getInstance("SHA256withECDSA").apply { initVerify(pub); update(data) }.verify(key.sign(data))
        assertTrue(ok)
        assertEquals(KeyStorage.SOFTWARE, key.storage)
        assertFalse(key.tryExportPrivateKey().exported)
    }

    @Test
    fun sha256Conhecido() {
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", sha256("abc".encodeToByteArray()).toHex())
    }
}
