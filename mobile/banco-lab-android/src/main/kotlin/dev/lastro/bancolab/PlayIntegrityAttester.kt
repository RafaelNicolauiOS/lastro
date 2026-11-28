package dev.lastro.bancolab

import android.content.Context
import android.util.Base64
import com.google.android.play.core.integrity.IntegrityManagerFactory
import com.google.android.play.core.integrity.IntegrityTokenRequest
import dev.lastro.sdk.AttestationEvidence
import dev.lastro.sdk.AttestationProvider
import dev.lastro.sdk.DeviceAttester
import dev.lastro.sdk.DeviceKey
import dev.lastro.sdk.sha256
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlin.coroutines.resume

/**
 * Play Integrity (classic request). The nonce binds the verdict to the server challenge and to the
 * transaction signing key. Without a Cloud project number the request is skipped and the backend
 * records the device as "nao_verificada".
 */
class PlayIntegrityAttester(private val context: Context, private val cloudProjectNumber: Long) : DeviceAttester {
    override val provider = AttestationProvider.PLAY_INTEGRITY

    override suspend fun attest(key: DeviceKey, challenge: String): AttestationEvidence {
        val base = AttestationEvidence(provider = provider.manifestValue, challenge = challenge)
        if (cloudProjectNumber == 0L) return base
        val nonce = Base64.encodeToString(
            sha256(challenge.encodeToByteArray() + key.publicKeySpki()),
            Base64.URL_SAFE or Base64.NO_WRAP or Base64.NO_PADDING,
        )
        val token = suspendCancellableCoroutine { cont ->
            IntegrityManagerFactory.create(context)
                .requestIntegrityToken(IntegrityTokenRequest.builder().setNonce(nonce).setCloudProjectNumber(cloudProjectNumber).build())
                .addOnSuccessListener { cont.resume(it.token()) }
                .addOnFailureListener { cont.resume(null) }
        }
        return base.copy(objectBase64 = token)
    }
}
