import LastroSdk
import XCTest
@testable import BancoLab

/// Variáveis (xcodebuild repassa TEST_RUNNER_<NOME> como <NOME>):
///   LASTRO_SAIDA      diretório onde gravar o manifesto
///   LASTRO_E2E        "1" para rodar o ponta a ponta contra o backend (poc/poc_ios.sh)
///   LASTRO_BASE_URL   URL do backend (ou do mitmproxy) e LASTRO_CENARIO = normal | mitm
final class BancoLabTests: XCTestCase {
    private var env: [String: String] { ProcessInfo.processInfo.environment }

    func testManifestoDeProducaoExigeSecureEnclave() throws {
        let json = LastroIos.shared.manifestJson(config: LabConfig.production, generatedAt: ISO8601DateFormatter().string(from: Date()))
        XCTAssertTrue(json.contains("\"armazenamento_chave\": \"secure_enclave\""), json)
        XCTAssertTrue(json.contains("\"provedor\": \"app_attest\""))
        XCTAssertEqual(LabConfig.pins.count, 2, "rode poc/preparar_tls.sh antes: pin principal e reserva")
        if let dir = env["LASTRO_SAIDA"] {
            try FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true)
            try (json + "\n").write(toFile: dir + "/banco-lab-ios.json", atomically: true, encoding: .utf8)
        }
    }

    func testChaveNoSecureEnclaveOuFalhaFechada() throws {
        let vault = SecureEnclaveVault(allowSoftware: true)
        vault.delete(alias: "lastro-teste")
        let key = vault.getOrCreate(alias: "lastro-teste")
        let export = key.tryExportPrivateKey()
        print("LASTRO_POC armazenamento=\(key.storage.manifestValue) exportou=\(export.exported) detalhe=\(export.detail)")
        if SecureEnclaveVault.secureEnclaveAvailable {
            // iPhone físico: chave no Secure Enclave e exportação recusada pelo hardware.
            XCTAssertEqual(key.storage, .secureEnclave)
            XCTAssertFalse(export.exported, export.detail)
        } else {
            // Simulador: a configuração de produção recusa a chave de software (falha fechada).
            XCTAssertEqual(key.storage, .software)
            let strict = LastroIos.shared.client(config: LabConfig.production, vault: vault)
            XCTAssertThrowsError(try strict.requireKey())
            print("LASTRO_POC falha_fechada=true (sem Secure Enclave, configuração de produção recusou a chave)")
        }
        vault.delete(alias: "lastro-teste")
    }

    func testAssinaturaVerificaComAChavePublica() throws {
        let vault = SecureEnclaveVault(allowSoftware: true)
        let key = vault.getOrCreate(alias: "lastro-teste-assinatura")
        defer { vault.delete(alias: "lastro-teste-assinatura") }
        let msg = Data("lastro-tx-v1\n{}".utf8)
        let sig = try XCTUnwrap(key.sign(data: IosPlatformKt.byteArrayFromNSData(data: msg)))
        let spki = IosPlatformKt.nsDataFromByteArray(bytes: key.publicKeySpki()) as Data
        let raw = spki.suffix(65)
        let pub = try XCTUnwrap(SecKeyCreateWithData(raw as CFData, [
            kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom, kSecAttrKeyClass: kSecAttrKeyClassPublic,
        ] as CFDictionary, nil))
        let sigData = IosPlatformKt.nsDataFromByteArray(bytes: sig) as Data
        XCTAssertTrue(SecKeyVerifySignature(pub, .ecdsaSignatureMessageX962SHA256, msg as CFData, sigData as CFData, nil))
    }

    func testPontaAPontaComOBackend() async throws {
        try XCTSkipUnless(env["LASTRO_E2E"] == "1", "defina TEST_RUNNER_LASTRO_E2E=1 (poc/poc_ios.sh)")
        let url = env["LASTRO_BASE_URL"] ?? "https://localhost:8443"
        let vault = SecureEnclaveVault(allowSoftware: LabConfig.allowSoftwareKey)
        let client = LastroIos.shared.client(config: LabConfig.make(minimum: LabConfig.runtime.minimumKeyStorage, baseUrl: url), vault: vault)
        if env["LASTRO_CENARIO"] == "mitm" {
            do {
                _ = try await client.requestChallenge()
                XCTFail("a conexão interceptada deveria ter sido recusada pelo pinning")
            } catch {
                print("LASTRO_POC pinning_recusou=true motivo=\(error.localizedDescription)")
            }
            return
        }
        let key = try client.requireKey()
        let challenge = try await client.requestChallenge()
        let spki = (key as? SecureEnclaveKey)?.publicKeySpkiData() ?? Data()
        let evidence = try await AppAttestAttester.evidence(challenge: challenge, signingKeySpki: spki)
        _ = try await client.registerWithEvidence(evidence: evidence)
        let result = try await client.sendPix(destinationKey: "pix@destino.banco-lab.example", amountCents: 7_700, description: "poc-ios")
        let ok = try XCTUnwrap(result as? PixResultAccepted, "\(result)")
        print("LASTRO_POC trace_id=\(ok.traceId) e2e=\(ok.body.endToEndId)")
    }
}
