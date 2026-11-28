package dev.lastro.bancolab

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import dev.lastro.sdk.AndroidKeyStoreVault
import dev.lastro.sdk.LastroClient
import dev.lastro.sdk.PinningConfig
import dev.lastro.sdk.PixResult
import dev.lastro.sdk.SecurityManifest
import dev.lastro.sdk.pinnedEngine
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.time.Instant

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val config = BancoLabConfig.runtimeConfig()
        val client = LastroClient(
            config = config,
            vault = AndroidKeyStoreVault(allowSoftwareForEmulator = BancoLabConfig.allowSoftwareKey),
            engine = pinnedEngine(PinningConfig(config.pins, trustOnlyPins = true)),
            attester = PlayIntegrityAttester(applicationContext, BuildConfig.CLOUD_PROJECT_NUMBER),
        )
        setContent { MaterialTheme { Surface(Modifier.fillMaxSize()) { BancoLabScreen(client) } } }
    }
}

@Composable
private fun BancoLabScreen(client: LastroClient) {
    val scope = rememberCoroutineScope()
    var keyInfo by remember { mutableStateOf("…") }
    var status by remember { mutableStateOf("Toque em Registrar dispositivo.") }
    var amount by remember { mutableStateOf("1000") }
    var destination by remember { mutableStateOf("pix@destino.banco-lab.example") }
    var registered by remember { mutableStateOf(false) }

    androidx.compose.runtime.LaunchedEffect(Unit) {
        keyInfo = withContext(Dispatchers.Default) {
            runCatching {
                val k = client.key
                val export = k.tryExportPrivateKey()
                buildString {
                    appendLine("Armazenamento: ${k.storage.manifestValue}")
                    if (BancoLabConfig.allowSoftwareKey) appendLine("Emulador: chave em software permitida só neste build de laboratório")
                    appendLine("Exportar chave privada: ${if (export.exported) "EXPORTOU (falha de segurança)" else "bloqueado"}")
                    append(export.detail)
                }
            }.getOrElse { "Recusado: ${it.message}" }
        }
    }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("Banco Lab", style = MaterialTheme.typography.headlineMedium)
        Text("App fictício de demonstração do SDK Lastro", style = MaterialTheme.typography.bodyMedium)
        Card(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp)) {
                Text("Chave de assinatura", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(6.dp))
                Text(keyInfo, Modifier.testTag("chave"), fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodySmall)
            }
        }
        Button(onClick = {
            scope.launch {
                status = "Registrando…"
                val r = withContext(Dispatchers.IO) { client.registerDevice() }
                registered = r.isSuccess
                status = r.fold({ "Dispositivo registrado: $it" }, { "Registro recusado: ${it.rootMessage()}" })
            }
        }, Modifier.fillMaxWidth().testTag("registrar")) { Text("Registrar dispositivo") }

        OutlinedTextField(destination, { destination = it }, Modifier.fillMaxWidth(), label = { Text("Chave Pix de destino") })
        OutlinedTextField(
            amount, { amount = it.filter(Char::isDigit) }, Modifier.fillMaxWidth().testTag("valor"),
            label = { Text("Valor em centavos") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        )
        Button(enabled = registered, onClick = {
            scope.launch {
                status = "Enviando…"
                val r = withContext(Dispatchers.IO) {
                    runCatching { client.sendPix(destination, amount.toLong(), "demo") }
                }
                status = r.fold({
                    when (it) {
                        is PixResult.Accepted -> "Pix aceito ${it.body.status}\nE2E ${it.body.endToEndId}\ntrace-id ${it.traceId}"
                        is PixResult.Rejected -> "Pix recusado (${it.httpStatus} ${it.error.code})\n${it.error.message}\ntrace-id ${it.traceId}"
                    }
                }, { "Conexão recusada: ${it.rootMessage()}" })
            }
        }, modifier = Modifier.fillMaxWidth().testTag("enviar")) { Text("Enviar Pix assinado") }

        Card(Modifier.fillMaxWidth()) {
            Text(status, Modifier.padding(16.dp).testTag("status"), fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodySmall)
        }
        Text("Manifesto de segurança", style = MaterialTheme.typography.titleMedium)
        Text(
            SecurityManifest.from(BancoLabConfig.config(), Instant.now().toString()).toJson(),
            fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodySmall,
        )
    }
}

private fun Throwable.rootMessage(): String = generateSequence(this) { it.cause }.last().message ?: toString()
