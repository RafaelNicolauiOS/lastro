import LastroSdk
import SwiftUI

@MainActor
final class BancoLabModel: ObservableObject {
    @Published var keyInfo = "…"
    @Published var status = "Toque em Registrar dispositivo."
    @Published var registered = false
    @Published var amount = "1000"
    @Published var destination = "pix@destino.banco-lab.example"

    let vault = SecureEnclaveVault(allowSoftware: LabConfig.allowSoftwareKey)
    lazy var client = LastroIos.shared.client(config: LabConfig.runtime, vault: vault)

    func loadKey() {
        do {
            let key = try client.requireKey()
            let export = key.tryExportPrivateKey()
            var lines = ["Armazenamento: \(key.storage.manifestValue)"]
            if key.storage == .software { lines.append("Sem Secure Enclave: chave de software aceita só neste build de laboratório") }
            lines.append("Exportar chave privada: \(export.exported ? "EXPORTOU (falha de segurança)" : "bloqueado")")
            lines.append(export.detail)
            lines.append("App Attest: \(AppAttestAttester.isSupported ? "disponível" : "indisponível (simulador)")")
            keyInfo = lines.joined(separator: "\n")
        } catch {
            keyInfo = "Recusado: \(error.localizedDescription)"
        }
    }

    func register() async {
        status = "Registrando…"
        do {
            let key = try client.requireKey()
            let challenge = try await client.requestChallenge()
            let spki = (key as? SecureEnclaveKey)?.publicKeySpkiData() ?? Data()
            let evidence = try await AppAttestAttester.evidence(challenge: challenge, signingKeySpki: spki)
            let id = try await client.registerWithEvidence(evidence: evidence)
            registered = true
            status = "Dispositivo registrado: \(id)"
        } catch {
            status = "Registro recusado: \(error.localizedDescription)"
        }
    }

    func sendPix() async {
        status = "Enviando…"
        do {
            let result = try await client.sendPix(destinationKey: destination, amountCents: Int64(amount) ?? 0, description: "demo")
            switch result {
            case let ok as PixResultAccepted:
                status = "Pix aceito \(ok.body.status)\nE2E \(ok.body.endToEndId)\ntrace-id \(ok.traceId)"
            case let no as PixResultRejected:
                status = "Pix recusado (\(no.httpStatus) \(no.error.code))\n\(no.error.message)\ntrace-id \(no.traceId)"
            default:
                status = "Resposta inesperada"
            }
        } catch {
            status = "Conexão recusada: \(error.localizedDescription)"
        }
    }

    var manifest: String {
        LastroIos.shared.manifestJson(config: LabConfig.production, generatedAt: ISO8601DateFormatter().string(from: Date()))
    }
}

struct ContentView: View {
    @StateObject private var model = BancoLabModel()

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                Text("Banco Lab").font(.largeTitle.bold())
                Text("App fictício de demonstração do SDK Lastro").foregroundStyle(.secondary)
                card(title: "Chave de assinatura", text: model.keyInfo).accessibilityIdentifier("chave")
                Button("Registrar dispositivo") { Task { await model.register() } }
                    .buttonStyle(.borderedProminent).frame(maxWidth: .infinity)
                TextField("Chave Pix de destino", text: $model.destination).textFieldStyle(.roundedBorder)
                TextField("Valor em centavos", text: $model.amount).textFieldStyle(.roundedBorder).keyboardType(.numberPad)
                Button("Enviar Pix assinado") { Task { await model.sendPix() } }
                    .buttonStyle(.borderedProminent).disabled(!model.registered)
                card(title: "Resultado", text: model.status).accessibilityIdentifier("status")
                Text("Manifesto de segurança").font(.headline)
                Text(model.manifest).font(.system(.caption2, design: .monospaced))
            }
            .padding()
        }
        .task { model.loadKey() }
    }

    private func card(title: String, text: String) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(title).font(.headline)
            Text(text).font(.system(.footnote, design: .monospaced))
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 12))
    }
}
