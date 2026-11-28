package dev.lastro.sdk

import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyInfo
import android.security.keystore.KeyProperties
import android.security.keystore.StrongBoxUnavailableException
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.engine.android.Android
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.PrivateKey
import java.security.Signature
import java.security.spec.ECGenParameterSpec
import javax.net.ssl.HttpsURLConnection

actual fun pinnedEngine(pinning: PinningConfig): HttpClientEngine {
    val ctx = sslContextFor(trustManagerFor(pinning))
    return Android.create {
        sslManager = { conn: HttpsURLConnection -> conn.sslSocketFactory = ctx.socketFactory }
    }
}

/**
 * P-256 key in AndroidKeyStore. Tries StrongBox first, then the TEE. A key that ends up in software
 * is deleted and rejected, unless [allowSoftwareForEmulator] is on (lab builds on the emulator only).
 */
class AndroidKeyStoreVault(private val allowSoftwareForEmulator: Boolean = false) : KeyVault {
    private val ks: KeyStore = KeyStore.getInstance(PROVIDER).apply { load(null) }

    override fun getOrCreate(alias: String): DeviceKey {
        if (!ks.containsAlias(alias)) generate(alias)
        val key = AndroidKey(alias, ks)
        if (key.storage == KeyStorage.SOFTWARE && !allowSoftwareForEmulator) {
            ks.deleteEntry(alias)
            throw HardwareKeyUnavailableException("este aparelho não tem StrongBox nem TEE para guardar a chave")
        }
        return key
    }

    private fun generate(alias: String) {
        fun spec(strongBox: Boolean) = KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_SIGN)
            .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
            .setDigests(KeyProperties.DIGEST_SHA256)
            .setIsStrongBoxBacked(strongBox)
            .build()
        val kpg = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, PROVIDER)
        try {
            kpg.initialize(spec(strongBox = true))
            kpg.generateKeyPair()
        } catch (_: StrongBoxUnavailableException) {
            kpg.initialize(spec(strongBox = false))
            kpg.generateKeyPair()
        }
    }

    class AndroidKey(override val alias: String, private val ks: KeyStore) : DeviceKey {
        private val privateKey: PrivateKey get() = ks.getKey(alias, null) as PrivateKey

        override val storage: KeyStorage by lazy {
            val info = KeyFactory.getInstance(privateKey.algorithm, PROVIDER).getKeySpec(privateKey, KeyInfo::class.java)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                when (info.securityLevel) {
                    KeyProperties.SECURITY_LEVEL_STRONGBOX -> KeyStorage.STRONGBOX
                    KeyProperties.SECURITY_LEVEL_TRUSTED_ENVIRONMENT -> KeyStorage.TEE
                    else -> KeyStorage.SOFTWARE
                }
            } else {
                @Suppress("DEPRECATION")
                if (info.isInsideSecureHardware) KeyStorage.TEE else KeyStorage.SOFTWARE
            }
        }

        override fun publicKeySpki(): ByteArray = ks.getCertificate(alias).publicKey.encoded

        override fun sign(data: ByteArray): ByteArray =
            Signature.getInstance("SHA256withECDSA").apply { initSign(privateKey); update(data) }.sign()

        override fun tryExportPrivateKey(): ExportAttempt {
            val encoded = runCatching { privateKey.encoded }.getOrNull()
            return if (encoded == null) {
                ExportAttempt(false, "AndroidKeyStore: PrivateKey.getEncoded() retornou null (material não sai do ${storage.manifestValue})")
            } else {
                ExportAttempt(true, "AndroidKeyStore devolveu ${encoded.size} bytes")
            }
        }
    }

    private companion object {
        const val PROVIDER = "AndroidKeyStore"
    }
}
