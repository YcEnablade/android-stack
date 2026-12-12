plugins {
    id("com.android.application")
}

android {
    namespace = "com.example.badapp"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.example.badapp"
        minSdk = 24
        targetSdk = 34
        versionCode = 0
        versionName = "0.1"
        ndk {
            abiFilters += listOf("armeabi-v7a")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("com.google.firebase:firebase-analytics:21.5.0")
    implementation("com.google.android.gms:play-services-ads:23.0.0")
}
