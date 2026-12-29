plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Stable signing: CI provides one permanent keystore via environment
// variables so every APK installs over the previous one. Without them
// (local builds) the default debug signing is used.
val keystorePath: String? = System.getenv("KEYSTORE_PATH")?.takeIf { it.isNotBlank() }
val keystorePassword: String? = System.getenv("KEYSTORE_PASSWORD")
val keyAliasName: String? = System.getenv("KEY_ALIAS")
val keyPasswordValue: String? = System.getenv("KEY_PASSWORD")

android {
    namespace = "com.gabbar.phone"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.gabbar.phone"
        minSdk = 26
        targetSdk = 35
        versionCode = 5
        versionName = "4.1"
    }

    signingConfigs {
        if (keystorePath != null) {
            create("stable") {
                storeFile = file(keystorePath)
                storePassword = keystorePassword
                keyAlias = keyAliasName
                keyPassword = keyPasswordValue
            }
        }
    }

    buildTypes {
        debug {
            if (keystorePath != null) {
                signingConfig = signingConfigs.getByName("stable")
            }
        }
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            if (keystorePath != null) {
                signingConfig = signingConfigs.getByName("stable")
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    // No heavy dependencies - Android framework + Kotlin stdlib only.
    implementation(kotlin("stdlib"))
}
