import java.io.FileInputStream
import java.util.Properties

val keystorePropsFile = rootProject.file("keystore.properties")
val keystoreProps = Properties().apply {
    if (keystorePropsFile.exists()) FileInputStream(keystorePropsFile).use { load(it) }
}

// CI supplies the release key through the environment so the keystore never
// enters the repository.
val envKeystore = System.getenv("SHARK_KEYSTORE")?.takeIf { it.isNotBlank() }

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.mikepenz.aboutlibraries.plugin")
}

android {
    namespace = "com.shark.kty"
    compileSdk {
        version = release(37) {
            minorApiLevel = 0
        }
    }
    buildToolsVersion = "37.0.0"
    defaultConfig {
        applicationId = "com.shark.kty.port"
        minSdk = 33
        targetSdk = 37
        // CI stamps the release tag so the in-app updater can compare versions.
        versionCode = System.getenv("SHARK_VERSION_CODE")?.toIntOrNull() ?: 1072
        versionName = System.getenv("SHARK_VERSION_NAME") ?: "2.5.24"
        buildConfigField(
            "boolean",
            "ALLOW_EXPERIMENTAL_PROFILES",
            System.getenv("SHARK_ALLOW_EXPERIMENTAL") ?: "false",
        )
        // The port app is self-built; it must not offer the official Shark-en APK.
        buildConfigField(
            "boolean",
            "ENABLE_UPDATE_CHECK",
            System.getenv("SHARK_ENABLE_UPDATE_CHECK") ?: "false",
        )
        ndk {
            abiFilters.add("arm64-v8a")
        }
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    signingConfigs {
        create("release") {
            if (keystorePropsFile.exists()) {
                storeFile = rootProject.file(keystoreProps["storeFile"] as String)
                storePassword = keystoreProps["storePassword"] as String
                keyAlias = keystoreProps["keyAlias"] as String
                keyPassword = keystoreProps["keyPassword"] as String
            } else if (envKeystore != null) {
                storeFile = file(envKeystore)
                storePassword = System.getenv("SHARK_STORE_PASSWORD")
                keyAlias = System.getenv("SHARK_KEY_ALIAS") ?: "shark"
                keyPassword = System.getenv("SHARK_KEY_PASSWORD")
            }
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.getByName("release")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    packaging {
        jniLibs {
            useLegacyPackaging = true
            keepDebugSymbols.add("**/libk61821.so")
            keepDebugSymbols.add("**/libksud_universal.so")
            keepDebugSymbols.add("**/libk61269.so")
            keepDebugSymbols.add("**/libk61258.so")
            keepDebugSymbols.add("**/libv2502.so")
            keepDebugSymbols.add("**/libk61238.so")
            keepDebugSymbols.add("**/libk66118.so")
            keepDebugSymbols.add("**/libsusfs_guard_lkm.so")
            keepDebugSymbols.add("**/libsusfs_guard_lkm_612.so")
            keepDebugSymbols.add("**/libhybridmount.so")
        }
    }
}


aboutLibraries {
    library {
        duplicationMode = com.mikepenz.aboutlibraries.plugin.DuplicateMode.MERGE
        duplicationRule = com.mikepenz.aboutlibraries.plugin.DuplicateRule.SIMPLE
    }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.09.00"))
    implementation("androidx.activity:activity-compose:1.13.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.11.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.11.0")
    implementation("io.github.itoseo:coui:0.0.1-alpha7")
    implementation("com.mikepenz:aboutlibraries-core:15.2.0")
    implementation("dev.rikka.shizuku:api:13.1.5")
    implementation("dev.rikka.shizuku:aidl:13.1.5")
    implementation("dev.rikka.shizuku:provider:13.1.5")
    implementation("dev.rikka.hidden:compat:4.4.0")
    compileOnly("dev.rikka.hidden:stub:4.4.0")
    implementation("com.github.roro2239:Stellar-API:1.0.3")
    implementation("org.bouncycastle:bcprov-jdk18on:1.80")
    implementation("org.bouncycastle:bcpkix-jdk18on:1.80")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
}















