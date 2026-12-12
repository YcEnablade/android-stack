plugins {
    id("com.android.application")
}

android {
    namespace = "com.yourco.cleanapp"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.yourco.cleanapp"
        minSdk = 26
        targetSdk = 36
        versionCode = 3
        versionName = "1.0.3"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
        }
    }

    bundle {
        language {
            enableSplit = false
        }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
}
