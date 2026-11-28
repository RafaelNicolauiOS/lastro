package dev.lastro.bancolab

import dev.lastro.sdk.AttestationProvider
import dev.lastro.sdk.KeyStorage
import dev.lastro.sdk.SecurityManifest
import java.io.File
import java.time.Instant
import org.junit.Test
import kotlin.test.assertTrue

/** Writes the app's security manifest from the same config the app uses at runtime. */
class ManifestoTest {
    @Test
    fun geraManifestoDoApp() {
        val json = SecurityManifest.from(BancoLabConfig.config(), Instant.now().toString()).toJson()
        assertTrue("\"armazenamento_chave\": \"tee\"" in json, json)
        assertTrue(BancoLabConfig.config().pins.size == 2, "rode poc/preparar_tls.sh antes: o app precisa de pin principal e reserva")
        val out = File("build/lastro-tmp/banco-lab-android.json")
        out.parentFile.mkdirs()
        out.writeText(json + "\n")
    }

    /** Contraprova: uma configuração fraca, gerada pelo mesmo SDK, tem de reprovar no núcleo. */
    @Test
    fun geraManifestoDeUmaConfiguracaoInsegura() {
        val fraca = BancoLabConfig.config().copy(
            app = "banco-lab-android-inseguro",
            minimumKeyStorage = KeyStorage.SOFTWARE,
            pins = BancoLabConfig.config().pins.take(1),
            attestation = AttestationProvider.NONE,
        )
        val out = File("build/lastro-tmp/inseguro/banco-lab-android-inseguro.json")
        out.parentFile.mkdirs()
        out.writeText(SecurityManifest.from(fraca, Instant.now().toString()).toJson() + "\n")
    }
}
