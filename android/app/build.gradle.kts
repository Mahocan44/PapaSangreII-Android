plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}

val requestedAbis = (project.findProperty("abis") as String?)
    ?.split(",")
    ?.map { it.trim() }
    ?.filter { it.isNotEmpty() }
    ?: listOf("arm64-v8a", "x86_64")

val buildPythonPath = (project.findProperty("buildPython") as String?)
    ?: System.getenv("CHAQUOPY_BUILD_PYTHON")
    ?: "python3"

android {
    namespace = "com.mahocan44.papasangre2"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.mahocan44.papasangre2"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0-tr"

        ndk {
            abiFilters += requestedAbis
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("debug")
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
        debug {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    androidResources {
        // Keep gamedata.pak and HRTF uncompressed so the APK can be memory-mapped directly
        noCompress += listOf("pak", "mhr")
    }

    packaging {
        jniLibs {
            useLegacyPackaging = false
        }
    }
}

chaquopy {
    defaultConfig {
        version = "3.12"
        buildPython(buildPythonPath)
        pip {
            install("numpy==1.26.2")
        }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("com.google.android.material:material:1.12.0")
}
