# Changelog

## 0.2.7

- Added revision-specific download consent, sequential model installation and cancellation on portable clients.
- Require real Linux generation and reuse the native Apple Silicon runner for the iPhone SDK build.

## 0.2.6

- Added verified local GGUF imports and an embedded CPU llama.cpp engine on desktop and iPhone.

## 0.2.5

- Added foreground local speech, wake-gated hands-free turns, speech controls and export on supported portable clients.
- Publish the exact nine verified payloads on a release request without a second matrix build.

## 0.2.4

- Added an ARM64 Android GGUF worker and verified private imports alongside the recovered app.
- Enforced generation completion and token counts on the production path.
- Added the optional Nuxel user microphone service, storage synchronization and download/removal locking.
- Extended endurance and emulator tests, pinned build inputs and added release download checks.
- Added the supplied logo and CI and repository-view badges.

See [release notes](docs/RELEASE-v0.2.4.md) and [qualification](docs/SOLIDNESS-CERTIFICATION-v0.2.4.md).

## 0.2.3

The [integration baseline](docs/RELEASE-v0.2.3.md) introduced native architecture checks, queue recovery and a separate integrity gate. Historical evidence is preserved in the [original report](docs/SOLIDNESS-CERTIFICATION-v0.2.3.md).
