# 0.2.7

- Made the release pipeline version-independent: `VERSION` now drives the tag, artifact filenames and publication gate, with a dedicated Release Identity job and explicit tag or authorized-dispatch publication.
- Promoted the iPhone ARM64 IPA to an independent **iPhone ARM64 IPA** CI job that certifies the IPA with `lipo`, `vtool`, `plutil`, `otool`, `nm` and `codesign` before upload.
- Added a single authoritative release manifest (`tools/release-manifest.json`) with end-to-end artifact normalization, format/metadata verification, checksum generation and safe idempotent publication recovery.
- Added genuine DMG staging for both Intel and Apple Silicon (Applications shortcut, license, UDZO, verify, read-only mount check, architecture, signature and self-check).
- Certified the staged IPA directly, fixed doubled Mac artifact prefixes and preserved separate CI input and release output directories.
- Added native iPhone GGUF streaming, confirmed model removal, icons and persistent non-listening preferences.
- Synchronized version metadata to 0.2.7 (Android versionCode 10207).

# 0.2.6 (unpublished)

- Split Linux x86_64 packaging into independent DEB and RPM jobs and artifacts.
- Renamed the Nuxel ARM64 RPM and promoted the iPhone ARM64 IPA to a first-class release target.
- Packaged Windows as a standalone EXE and macOS as native DMGs.
- Added exact eleven-asset integrity and post-publication verification gates.
- Synchronized version metadata to 0.2.6.

# Changelog

## 0.2.5

- Added foreground local speech, wake-gated hands-free turns, speech controls and export on supported portable clients.
- Publish the exact nine verified payloads on a release request without a second matrix build.

## 0.2.4

- Added an ARM64 Android GGUF worker and verified private imports alongside the recovered app.
- Enforced generation completion, token counts and zero-status worker exits on the production path.
- Added the optional Nuxel user microphone service, storage synchronization and download/removal locking.
- Added portable indexed-GGUF inference, verified model downloads and foreground hands-free controls.
- Extended endurance, browser, emulator and recovery tests, pinned build inputs and added release download checks.
- Fixed CI artifact provenance to select the dependency inventory from `VERSION` and made release publication independent of Bash 4-only `mapfile`.
- Added the supplied logo and CI and repository-view badges.

See [release notes](docs/RELEASE-v0.2.4.md), [qualification](docs/SOLIDNESS-CERTIFICATION-v0.2.4.md) and [execution ledger](docs/EXECUTION-v0.2.4.md).

## 0.2.3

The [integration baseline](docs/RELEASE-v0.2.3.md) introduced native architecture checks, queue recovery and a separate integrity gate. Historical evidence is preserved in the [original report](docs/SOLIDNESS-CERTIFICATION-v0.2.3.md).
