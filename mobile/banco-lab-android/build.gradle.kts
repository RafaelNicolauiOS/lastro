import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
}

// Pins gerados por poc/preparar_tls.sh (não versionados). Sem eles o app não conecta: falha fechada.
val pins = Properties().apply {
    val f = rootProject.file("config/lab-pins.properties")
    if (f.exists()) f.inputStream().use(::load)
}

fun prop(name: String, default: String = "") = (project.findProperty(name) as String?) ?: System.getenv(name) ?: default

android {
    namespace = "dev.lastro.bancolab"
    compileSdk = libs.versions.android.compileSdk.get().toInt()

    defaultConfig {
        applicationId = "dev.lastro.bancolab"
        minSdk = libs.versions.android.minSdk.get().toInt()
        targetSdk = libs.versions.android.targetSdk.get().toInt()
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"

        // 10.0.2.2 é o host visto de dentro do emulador.
        buildConfigField("String", "BASE_URL", "\"${prop("LASTRO_BASE_URL", "https://10.0.2.2:8443")}\"")
        buildConfigField("String", "PIN_PRINCIPAL", "\"${pins.getProperty("pin_principal", "")}\"")
        buildConfigField("String", "PIN_RESERVA", "\"${pins.getProperty("pin_reserva", "")}\"")
        // Play Integrity precisa de um projeto Google Cloud; vazio = atestação não verificável no laboratório.
        buildConfigField("long", "CLOUD_PROJECT_NUMBER", "${prop("LASTRO_CLOUD_PROJECT_NUMBER", "0")}L")
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    testOptions {
        unitTests.isReturnDefaultValues = true
    }
}

kotlin {
    jvmToolchain(17)
}

dependencies {
    implementation(project(":sdk"))
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(platform(libs.compose.bom))
    implementation(libs.compose.ui)
    implementation(libs.compose.material3)
    implementation(libs.compose.ui.tooling.preview)
    implementation(libs.play.integrity)

    testImplementation(libs.junit)
    testImplementation(libs.kotlin.test)

    androidTestImplementation(libs.androidx.test.runner)
    androidTestImplementation(libs.androidx.test.ext.junit)
    androidTestImplementation(libs.kotlin.test)
    androidTestImplementation(libs.kotlinx.coroutines.test)
}

// Gera o manifesto de segurança do app a partir da MESMA configuração usada em runtime.
tasks.register<Copy>("manifestoLastro") {
    group = "lastro"
    description = "Gera build/lastro/banco-lab-android.json (consumido por 'lastro collect mobile')"
    dependsOn("testDebugUnitTest")
    from(layout.buildDirectory.dir("lastro-tmp"))
    into(layout.buildDirectory.dir("lastro"))
}
