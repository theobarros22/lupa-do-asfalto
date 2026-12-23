plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.ksp)
}

// Fixtures comuns a app, API e painel: usadas no lugar, sem cópia (ADR-0003 J-01).
val fixtures = "../docs/protocols/fixtures"

android {
    namespace = "br.lupa.asfalto"
    compileSdk { version = release(37) { minorApiLevel = 0 } }

    defaultConfig {
        applicationId = "br.lupa.asfalto"
        minSdk = 34
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        // Rodam em passos, com o processo morto entre eles: ver ci/ e README.md.
        testInstrumentationRunnerArguments["notClass"] =
            "br.lupa.asfalto.ProcessoMorto,br.lupa.asfalto.ProvaConjunta"
    }
    buildFeatures { buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    sourceSets {
        getByName("test").resources.directories += fixtures
        getByName("androidTest").assets.directories += listOf(fixtures, "schemas")
    }
}

ksp { arg("room.schemaLocation", "$projectDir/schemas") }

dependencies {
    implementation(libs.activity)
    implementation(libs.camera.camera2)
    implementation(libs.camera.lifecycle)
    implementation(libs.coroutines.android)
    implementation(libs.lifecycle.service)
    implementation(libs.room.runtime)
    implementation(libs.work.runtime)
    implementation(libs.okhttp)
    implementation(libs.serialization.json)
    ksp(libs.room.compiler)

    testImplementation(libs.junit)

    androidTestImplementation(libs.junit)
    androidTestImplementation(libs.test.runner)
    androidTestImplementation(libs.room.testing)
    androidTestImplementation(libs.okhttp.mockwebserver)
}
