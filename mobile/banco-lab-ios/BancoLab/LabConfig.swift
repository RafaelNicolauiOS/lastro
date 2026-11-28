import Foundation
import LastroSdk

/// Configuração de segurança do app iOS. O manifesto é gerado a partir de `production`.
enum LabConfig {
    static var pins: [String] {
        ["LASTRO_PIN_PRINCIPAL", "LASTRO_PIN_RESERVA"].compactMap {
            (Bundle.main.object(forInfoDictionaryKey: $0) as? String).flatMap { $0.isEmpty ? nil : $0 }
        }
    }

    static var baseUrl: String {
        ProcessInfo.processInfo.environment["LASTRO_BASE_URL"]
            ?? (Bundle.main.object(forInfoDictionaryKey: "LASTRO_BASE_URL") as? String)
            ?? "https://localhost:8443"
    }

    static var isSimulator: Bool {
        #if targetEnvironment(simulator)
        return true
        #else
        return false
        #endif
    }

    /// O simulador não tem Secure Enclave: só builds DEBUG no simulador aceitam chave em software.
    static var allowSoftwareKey: Bool {
        #if DEBUG
        return isSimulator
        #else
        return false
        #endif
    }

    static func make(minimum: KeyStorage, baseUrl: String = LabConfig.baseUrl) -> LastroConfig {
        LastroIos.shared.config(
            app: "banco-lab-ios",
            appVersion: Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "0.1.0",
            baseUrl: baseUrl,
            pins: pins,
            pinnedDomains: ["api.banco-lab.example", "localhost"],
            minimumKeyStorage: minimum,
            attestation: .appAttest
        )
    }

    /// O que o app exige em produção: chave no Secure Enclave.
    static var production: LastroConfig { make(minimum: .secureEnclave) }

    /// O que roda agora: igual a `production`, exceto em DEBUG no simulador.
    static var runtime: LastroConfig { make(minimum: allowSoftwareKey ? .software : .secureEnclave) }
}
