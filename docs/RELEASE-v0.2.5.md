# PenGuru Squad 0.2.5 developer builds

Desktop and iPhone now share PenGuru’s identity, spoken ChatBird and CodeBird selection, the Nuxel transcript sanitizer, Android talkback formatting and conversation export.

Open Beak and press Listen. Say “PenGuru CodeBird sort in Python”. By default you can review the message before sending it. Hands-free mode sends a recognized request after each wake phrase, pauses capture for the response and resumes after local speech finishes. Say “PenGuru stop” or use Mute. Leaving the page disarms capture.

Desktop needs a browser supporting on-device English SpeechRecognition and an installed local English language pack. On iPhone, allow microphone and speech access on a device with on-device English recognition. Neither client enables cloud fallback. Read aloud needs a local English synthesis voice. Export saves a plain text transcript on desktop or opens the iOS share sheet.

The desktop backend still uses external llama-server instances. The iPhone client uses Foundation Models when available. Neither client imports Android GGUF packages, installs runtimes or runs a background microphone service. Android and Nuxel retain their own model and voice services. See the [previous release guide](RELEASE-v0.2.4.md) for verified Android models and upgrade limitations.

The APK uses a fresh debug key, the IPA requires signing and provisioning, macOS uses ad hoc signatures, and Windows is portable. Verify the nine files against SHA256SUMS and compare BUILD.txt with the tag commit. Never remove an existing Android installation to work around signing differences.

## Publication checkpoint

The developer prerelease is at https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.5. Download the nine payloads with `SHA256SUMS` and `BUILD.txt`, verify with `sha256sum -c SHA256SUMS`, and compare `BUILD.txt` with commit `1d9e2fff737711de8c8cdc43068df63818efb91d` and hosted run `52619002376`.
