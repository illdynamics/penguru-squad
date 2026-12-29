# PenGuru Squad 0.2.6 developer builds

Desktop and iPhone add CPU-only, offline llama.cpp generation. No server, model download or cloud account is required once you import verified weights. These packages contain the runtime, with its license, and exclude all model weights.

1. Review the licenses and obtain the exact Q4_K_M weights listed in the [Android catalog](RELEASE-v0.2.4.md#android-models). Keep at least the file size plus 256 MiB free for staging. SmolLM2 is the smallest option.
2. Open **Model library**. Select the corresponding entry, then **Import GGUF**. A file with the wrong digest or size will be rejected. Desktop keeps verified files in ~/.penguru-squad/models. iPhone uses private Application Support storage.
3. Choose SmolLM2 for both birds, or import both large files and select the ChatBird / CodeBird engine. Send a short prompt. The context is 2,048 tokens with up to 256 generated tokens. Model files are rechecked on use. Large models require sufficient available memory.
4. Use Stop to cancel. Switching to rules or another engine is explicit. Existing llama-server and Apple system model options remain independent.

[Voice and export instructions](RELEASE-v0.2.5.md) still apply. The portable clients use foreground speech, file imports and completed responses. They do not replicate Android background services, all download catalogs, system actions or live token display. The iPhone IPA needs signing and provisioning, the Android APK uses a fresh debug key, the Mac bundles are ad hoc signed and Windows is portable. Retain the previous installers and avoid uninstalling the original Android application.
