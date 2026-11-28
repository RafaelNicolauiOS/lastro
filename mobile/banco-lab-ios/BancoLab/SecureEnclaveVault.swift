import Foundation
import LastroSdk
import Security

/// Chave P-256 no Secure Enclave. Sem Secure Enclave (simulador), cria uma chave de software no
/// keychain e declara `software`: o SDK a recusa sempre que a configuração exigir Secure Enclave.
final class SecureEnclaveVault: NSObject, KeyVault {
    private let allowSoftware: Bool

    init(allowSoftware: Bool) {
        self.allowSoftware = allowSoftware
    }

    static var secureEnclaveAvailable: Bool {
        // Uma chave efêmera no Secure Enclave só é criada se o hardware existir.
        var error: Unmanaged<CFError>?
        guard let access = SecAccessControlCreateWithFlags(nil, kSecAttrAccessibleWhenUnlockedThisDeviceOnly, .privateKeyUsage, &error) else { return false }
        let attrs: [String: Any] = [
            kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrKeySizeInBits as String: 256,
            kSecAttrTokenID as String: kSecAttrTokenIDSecureEnclave,
            kSecPrivateKeyAttrs as String: [kSecAttrIsPermanent as String: false, kSecAttrAccessControl as String: access],
        ]
        return SecKeyCreateRandomKey(attrs as CFDictionary, &error) != nil
    }

    func getOrCreate(alias: String) -> DeviceKey {
        let tag = Data("dev.lastro.\(alias)".utf8)
        if let existing = Self.find(tag: tag) {
            return SecureEnclaveKey(alias: alias, privateKey: existing.key, storage: existing.storage)
        }
        let hardware = Self.secureEnclaveAvailable
        var attrs: [String: Any] = [
            kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrKeySizeInBits as String: 256,
        ]
        var priv: [String: Any] = [kSecAttrIsPermanent as String: true, kSecAttrApplicationTag as String: tag]
        if hardware {
            attrs[kSecAttrTokenID as String] = kSecAttrTokenIDSecureEnclave
            priv[kSecAttrAccessControl as String] = SecAccessControlCreateWithFlags(
                nil, kSecAttrAccessibleWhenUnlockedThisDeviceOnly, .privateKeyUsage, nil)!
        } else {
            priv[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
            priv[kSecAttrIsExtractable as String] = false
        }
        attrs[kSecPrivateKeyAttrs as String] = priv
        var error: Unmanaged<CFError>?
        guard let key = SecKeyCreateRandomKey(attrs as CFDictionary, &error) else {
            return UnavailableKey(alias: alias, reason: error?.takeRetainedValue().localizedDescription ?? "falha ao criar chave")
        }
        return SecureEnclaveKey(alias: alias, privateKey: key, storage: hardware ? .secureEnclave : .software)
    }

    func delete(alias: String) {
        let q: [String: Any] = [kSecClass as String: kSecClassKey, kSecAttrApplicationTag as String: Data("dev.lastro.\(alias)".utf8)]
        SecItemDelete(q as CFDictionary)
    }

    private static func find(tag: Data) -> (key: SecKey, storage: KeyStorage)? {
        let q: [String: Any] = [
            kSecClass as String: kSecClassKey,
            kSecAttrApplicationTag as String: tag,
            kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom,
            kSecReturnRef as String: true,
            kSecReturnAttributes as String: true,
        ]
        var out: CFTypeRef?
        guard SecItemCopyMatching(q as CFDictionary, &out) == errSecSuccess, let dict = out as? [String: Any],
              let ref = dict[kSecValueRef as String] else { return nil }
        let token = dict[kSecAttrTokenID as String] as? String
        // swiftlint:disable:next force_cast
        return (ref as! SecKey, token == (kSecAttrTokenIDSecureEnclave as String) ? .secureEnclave : .software)
    }
}

final class SecureEnclaveKey: NSObject, DeviceKey {
    let alias: String
    let storage: KeyStorage
    private let privateKey: SecKey

    /// Prefixo DER que transforma o ponto EC (65 bytes) em SubjectPublicKeyInfo.
    private static let spkiPrefix: [UInt8] = [0x30, 0x59, 0x30, 0x13, 0x06, 0x07, 0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x02, 0x01,
                                              0x06, 0x08, 0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x03, 0x01, 0x07, 0x03, 0x42, 0x00]

    init(alias: String, privateKey: SecKey, storage: KeyStorage) {
        self.alias = alias
        self.privateKey = privateKey
        self.storage = storage
    }

    func publicKeySpkiData() -> Data {
        let pub = SecKeyCopyPublicKey(privateKey)!
        let raw = SecKeyCopyExternalRepresentation(pub, nil)! as Data
        return Data(Self.spkiPrefix) + raw
    }

    func publicKeySpki() -> KotlinByteArray {
        IosPlatformKt.byteArrayFromNSData(data: publicKeySpkiData())
    }

    func sign(data: KotlinByteArray) -> KotlinByteArray? {
        let message = IosPlatformKt.nsDataFromByteArray(bytes: data) as Data
        var error: Unmanaged<CFError>?
        guard let sig = SecKeyCreateSignature(privateKey, .ecdsaSignatureMessageX962SHA256, message as CFData, &error) else { return nil }
        return IosPlatformKt.byteArrayFromNSData(data: sig as Data)
    }

    func tryExportPrivateKey() -> ExportAttempt {
        var error: Unmanaged<CFError>?
        if let data = SecKeyCopyExternalRepresentation(privateKey, &error) as Data? {
            return ExportAttempt(exported: true, detail: "SecKeyCopyExternalRepresentation devolveu \(data.count) bytes")
        }
        let reason = error?.takeRetainedValue().localizedDescription ?? "erro desconhecido"
        return ExportAttempt(exported: false, detail: "SecKeyCopyExternalRepresentation recusou: \(reason)")
    }
}

/// Chave que não pôde ser criada: declara software e nunca assina.
final class UnavailableKey: NSObject, DeviceKey {
    let alias: String
    let storage: KeyStorage = .software
    private let reason: String

    init(alias: String, reason: String) {
        self.alias = alias
        self.reason = reason
    }

    func publicKeySpki() -> KotlinByteArray { KotlinByteArray(size: 0) }
    func sign(data _: KotlinByteArray) -> KotlinByteArray? { nil }
    func tryExportPrivateKey() -> ExportAttempt { ExportAttempt(exported: false, detail: reason) }
}
