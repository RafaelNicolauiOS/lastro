import CryptoKit
import DeviceCheck
import Foundation
import LastroSdk

/// App Attest. `clientData` = desafio do servidor + SPKI da chave de transações, o mesmo que o
/// backend recompõe (backend-mock/App.kt). Só funciona em iPhone físico: no simulador `isSupported` é falso.
enum AppAttestAttester {
    private static let keyIdDefaultsKey = "dev.lastro.appattest.keyId"

    static var isSupported: Bool { DCAppAttestService.shared.isSupported }

    static func evidence(challenge: String, signingKeySpki: Data) async throws -> AttestationEvidence {
        let service = DCAppAttestService.shared
        guard service.isSupported else {
            return LastroIos.shared.evidence(provider: "app_attest", objectBase64: nil, keyId: nil, challenge: challenge)
        }
        let keyId: String
        if let saved = UserDefaults.standard.string(forKey: keyIdDefaultsKey) {
            keyId = saved
        } else {
            keyId = try await service.generateKey()
            UserDefaults.standard.set(keyId, forKey: keyIdDefaultsKey)
        }
        let clientData = Data(challenge.utf8) + signingKeySpki
        let hash = Data(SHA256.hash(data: clientData))
        let attestation = try await service.attestKey(keyId, clientDataHash: hash)
        return LastroIos.shared.evidence(
            provider: "app_attest", objectBase64: attestation.base64EncodedString(), keyId: keyId, challenge: challenge)
    }
}
