plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}

android {
    namespace = "io.github.shengmojiaogexing.openflashtrigger"
    compileSdk = 34

    defaultConfig {
        applicationId = "io.github.shengmojiaogexing.openflashtrigger"
        minSdk = 26
        targetSdk = 34
        versionCode = 21
        versionName = "4.4.2"
        testInstrumentationRunner = "io.github.shengmojiaogexing.openflashtrigger.FirmwareArchiveRunner"

        ndk {
            abiFilters += listOf("arm64-v8a")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
    }

    // Explicit local QA only. Keep the normal release signing configuration unchanged.
    if (providers.gradleProperty("openflashTestReleaseWithDebugKey").orNull == "true") {
        testBuildType = "release"
        buildTypes.getByName("release").signingConfig = signingConfigs.getByName("debug")
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

val firmwarePython = providers.gradleProperty("buildPython")
    .orElse(providers.environmentVariable("PYTHON"))
    .orElse(if (System.getProperty("os.name").startsWith("Windows")) "C:/Program Files/Python312/python.exe" else "python3.12")
val generatedPython = layout.buildDirectory.dir("generated/firmwarePython")
val prepareFirmwarePython by tasks.registering(Exec::class) {
    val repo = rootDir.parentFile
    workingDir(repo)
    inputs.files(fileTree(repo.resolve("keypatch")) { include("*.py", "devices/**/*.py", "families/**/*.py") },
        fileTree(repo.resolve("flasher")) { include("*.py") },
        repo.resolve("studio/official_sources.json"), repo.resolve("scripts/sync_android_python.py"),
        repo.resolve("openflash_update.py"), file("src/main/python/mobile_studio_api.py"))
    outputs.dir(generatedPython)
    commandLine(firmwarePython.get(), "scripts/sync_android_python.py", "--gradle")
}
tasks.matching { it.name.startsWith("merge") && it.name.endsWith("PythonSources") }
    .configureEach { dependsOn(prepareFirmwarePython) }

chaquopy {
    sourceSets.getByName("main").setSrcDirs(listOf(generatedPython.get().asFile))
    defaultConfig {
        version = "3.12"
        buildPython(firmwarePython.get())
    }
}

// Private test vectors can change outside the Gradle project, including in place.
// Ensure a run with local firmware never reuses a cached fixture-free result.
tasks.withType<org.gradle.api.tasks.testing.Test>().configureEach {
    val index = providers.environmentVariable("OPENFLASH_TEST_FIRMWARE_INDEX").orElse("")
    inputs.property("firmwareIndex", index)
    outputs.upToDateWhen { index.get().isBlank() }
    outputs.doNotCacheIf("Private firmware fixtures") { index.get().isNotBlank() }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("com.google.android.material:material:1.12.0")
    // Godox supplies a number of G1/G2 models only as RAR 4 or RAR 5.
    implementation("me.zhanghai.android.libarchive:library:1.1.6") {
        // The annotations are already included by AndroidX on this SDK.
        exclude(group = "androidx.annotation", module = "annotation")
    }
    testImplementation("junit:junit:4.13.2")
}
