package dev.lastro.bancolab

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import dev.lastro.sdk.AndroidKeyStoreVault
import dev.lastro.sdk.HardwareKeyUnavailableException
import dev.lastro.sdk.KeyStorage
import dev.lastro.sdk.LastroClient
import dev.lastro.sdk.PinningConfig
import dev.lastro.sdk.PixResult
import dev.lastro.sdk.pinnedEngine
import kotlinx.coroutines.runBlocking
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertIs
import kotlin.test.assertTrue

/**
 * End-to-end on the device/emulator with the real stack: AndroidKeyStore + Android engine + pinning.
 * Needs the backend on the host (poc/poc_android.sh). The URL comes from the instrumentation arg "url".
 */
@RunWith(AndroidJUnit4::class)
class PocAndroidTest {
    private val args = InstrumentationRegistry.getArguments()
    private val config = BancoLabConfig.runtimeConfig().copy(baseUrl = args.getString("url") ?: BuildConfig.BASE_URL)

    private fun client() = LastroClient(
        config,
        AndroidKeyStoreVault(allowSoftwareForEmulator = BancoLabConfig.allowSoftwareKey),
        pinnedEngine(PinningConfig(config.pins, trustOnlyPins = true)),
    )

    @Test
    fun chaveNaoExportavelNoKeyStore() {
        val key = client().key
        val export = key.tryExportPrivateKey()
        println("LASTRO_POC armazenamento=${key.storage.manifestValue} exportou=${export.exported} detalhe=${export.detail}")
        assertFalse(export.exported, export.detail)
    }

    /** With the production config a software key is refused: the SDK fails closed. */
    @Test
    fun configuracaoDeProducaoRecusaChaveEmSoftware() {
        val strict = LastroClient(
            BancoLabConfig.config(),
            AndroidKeyStoreVault(allowSoftwareForEmulator = true),
            pinnedEngine(PinningConfig(config.pins, trustOnlyPins = true)),
            keyAlias = "lastro-teste-estrito",
        )
        val storage = AndroidKeyStoreVault(allowSoftwareForEmulator = true).getOrCreate("lastro-teste-estrito").storage
        if (storage == KeyStorage.SOFTWARE) {
            assertFailsWith<HardwareKeyUnavailableException> { strict.key }
            println("LASTRO_POC falha_fechada=true (chave em software recusada pela configuração de produção)")
        } else {
            assertTrue(strict.key.storage.hardware)
            println("LASTRO_POC falha_fechada=nao_aplicavel (aparelho tem ${storage.manifestValue})")
        }
    }

    @Test
    fun pixAssinadoNoAparelhoChegaAoMockSpi() = runBlocking {
        if (args.getString("cenario") == "mitm") return@runBlocking
        val c = client()
        c.registerDevice().getOrThrow()
        val r = c.sendPix("pix@destino.banco-lab.example", 4_200, "poc-android")
        assertIs<PixResult.Accepted>(r)
        println("LASTRO_POC trace_id=${r.traceId} e2e=${r.body.endToEndId}")
    }

    @Test
    fun conexaoInterceptadaERecusadaPeloPinning() = runBlocking {
        if (args.getString("cenario") != "mitm") return@runBlocking
        val r = client().registerDevice()
        val msg = generateSequence(r.exceptionOrNull()) { it.cause }.mapNotNull { it.message }.joinToString(" | ")
        println("LASTRO_POC pinning_recusou=${r.isFailure} motivo=$msg")
        assertTrue(r.isFailure)
        assertTrue("pinning" in msg, msg)
    }
}
