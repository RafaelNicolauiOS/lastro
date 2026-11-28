plugins {
    alias(libs.plugins.kotlin.jvm)
    alias(libs.plugins.kotlin.serialization)
    application
}

kotlin {
    jvmToolchain(17)
    compilerOptions {
        optIn.add("kotlin.io.encoding.ExperimentalEncodingApi")
        optIn.add("kotlin.time.ExperimentalTime")
    }
}

application {
    mainClass.set("dev.lastro.backend.MainKt")
}

dependencies {
    implementation(project(":sdk"))
    implementation(libs.ktor.server.core)
    implementation(libs.ktor.server.netty)
    implementation(libs.ktor.server.content.negotiation)
    implementation(libs.ktor.server.status.pages)
    implementation(libs.ktor.server.call.logging)
    implementation(libs.ktor.serialization.kotlinx.json)
    implementation(libs.ktor.client.cio)
    implementation(libs.logback.classic)

    testImplementation(libs.kotlin.test)
    testImplementation(libs.ktor.server.test.host)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation("org.bouncycastle:bcpkix-jdk18on:1.80")
}

tasks.test {
    useJUnitPlatform()
}

// Cliente de laboratório (mesmo SDK dos apps, alvo JVM): ./gradlew :backend-mock:cliente --args="pix ..."
tasks.register<JavaExec>("cliente") {
    group = "lastro"
    description = "Cliente JVM do Banco Lab, usado nos roteiros da POC (mitmproxy)"
    classpath = sourceSets["main"].runtimeClasspath
    mainClass.set("dev.lastro.backend.ClienteLabKt")
    workingDir = rootProject.projectDir
}

tasks.named<JavaExec>("run") {
    workingDir = rootProject.projectDir
}
