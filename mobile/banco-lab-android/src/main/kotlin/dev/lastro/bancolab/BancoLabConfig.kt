package dev.lastro.bancolab

import android.os.Build
import dev.lastro.sdk.AttestationProvider
import dev.lastro.sdk.KeyStorage
import dev.lastro.sdk.LastroConfig

/** Security configuration of the Banco Lab Android app. The manifest is generated from this object. */
object BancoLabConfig {
    fun config(): LastroConfig = LastroConfig(
        app = "banco-lab-android",
        platform = "android",
        appVersion = BuildConfig.VERSION_NAME,
        baseUrl = BuildConfig.BASE_URL,
        pins = listOf(BuildConfig.PIN_PRINCIPAL, BuildConfig.PIN_RESERVA).filter { it.isNotEmpty() },
        pinnedDomains = listOf("api.banco-lab.example", "10.0.2.2"),
        // StrongBox quando existir; TEE é o mínimo aceito. Chave em software é recusada.
        minimumKeyStorage = KeyStorage.TEE,
        attestation = AttestationProvider.PLAY_INTEGRITY,
    )

    /**
     * Config used at runtime. Identical to [config] except on a debug build running on an emulator,
     * where the minimum drops to software so the lab can run. The manifest always uses [config].
     */
    fun runtimeConfig(): LastroConfig =
        if (allowSoftwareKey) config().copy(minimumKeyStorage = KeyStorage.SOFTWARE) else config()

    /**
     * The emulator has no secure hardware. Only debug builds running on an emulator may use a
     * software key, and the screen says so. Release builds never do.
     */
    val allowSoftwareKey: Boolean
        get() = BuildConfig.DEBUG && isEmulator()

    fun isEmulator(): Boolean =
        Build.FINGERPRINT.contains("generic") || Build.FINGERPRINT.contains("emulator") ||
            Build.HARDWARE.contains("ranchu") || Build.HARDWARE.contains("goldfish") || Build.PRODUCT.contains("sdk")
}
