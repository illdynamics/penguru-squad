# PenGuru Squad 0.2.7 developer builds

[Download the verified developer prerelease](https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.7) or check the [published inventory and SHA-256 values](EXECUTION-v0.2.7.md#published-developer-prerelease).

This release is a developer prerelease with eight platform distributions and one source archive. The authoritative version is `VERSION` (`0.2.7`); every payload filename and the release tag are derived from it, so future versions need no workflow edits.

## Download matrix

| Display name | Release filename | Architecture |
|---|---|---|
| Android ARM64 APK | `penguru-squad-v0.2.7-android-arm64.apk` | arm64 (debug-signed) |
| Linux x86_64 DEB | `penguru-squad-v0.2.7-linux-x86_64.deb` | amd64 |
| Linux x86_64 RPM | `penguru-squad-v0.2.7-linux-x86_64.rpm` | x86_64 |
| Nuxel ARM64 RPM | `penguru-squad-v0.2.7-nuxel-arm64.rpm` | aarch64 |
| Windows x86_64 EXE | `penguru-squad-v0.2.7-windows-x86_64.exe` | AMD64 |
| Mac Intel DMG | `penguru-squad-v0.2.7-mac-intel.dmg` | x86_64 |
| Mac Silicon DMG | `penguru-squad-v0.2.7-mac-silicon.dmg` | arm64 |
| iPhone ARM64 IPA | `penguru-squad-v0.2.7-iphone-arm64-unsigned.ipa` | arm64 |
| Source ZIP | `penguru-squad-v0.2.7-source.zip` | source |

`SHA256SUMS` and `BUILD.txt` complete the eleven custom release assets. Verify with `sha256sum -c SHA256SUMS` and compare `BUILD.txt` with the tag commit.

## iPhone recovery

No v0.2.6 release was published. [The failing job](https://github.com/illdynamics/penguru-squad/actions/runs/52663679856) built and staged a device IPA. Certification then requested a filename containing an extra v. A subsequent run failed to acquire an Apple runner. Certification now reads the exact file uploaded by the iPhone job.

## Installation and rollback

Verify SHA256SUMS and the source commit first. Keep a copy of the previous package and export conversations before upgrading. Mount the matching Mac image and drag PenGuru.app into Applications. Replace the Windows executable with the verified download. Use apt install or dnf install with the local package path on Linux. For rollback, reinstall the previous compatible build and restore your backup. Android debug certificates can change between builds. If Android refuses an update, back up data before uninstalling because removal deletes app data.

For iPhone, use an authorized Apple development team and matching App ID, certificate, registered device and provisioning profile. Sign the app with that team using Xcode, verify the signature and profile, then install the signed build through Xcode on the paired device. The public IPA is unsigned. Use SmolLM2 first on older phones. The iOS 16 deployment target establishes compilation compatibility only.

## Platform notes

- **Android:** debug-signed APK, ARM64 JNI inference and local speech; versionName `0.2.7`, versionCode `10207`.
- **Linux DEB/RPM:** separate native x86_64 packages, verified GGUF support, Python 3.10+ and xdg-utils.
- **Nuxel:** native aarch64 RPM with llama.cpp, Whisper, PenGuru service integration and explicit owner activation. It is not a generic desktop replacement.
- **Windows:** standalone PyInstaller EXE with bundled native runtime and resources; unsigned developer distribution.
- **macOS:** separate Intel and Apple Silicon `.app` bundles inside genuine UDZO DMGs. Each staging directory contains `PenGuru.app`, an `Applications` shortcut and the llama.cpp license; both DMGs are verified, mounted read-only, architecture-checked, signature-checked and self-checked.
- **iPhone:** genuine `iphoneos` ARM64 app in a structurally validated IPA, targeting iOS 16 (iPhone X and newer). The public IPA uses the iOS 18.5 SDK and includes native GGUF and rules. Foundation Models require rebuilding with an iOS 26 SDK and remain gated by device availability. The IPA is unsigned and needs Apple signing and provisioning (a developer certificate and provisioning profile) before installation; it is not directly installable as published. No physical-device install or inference has been certified here.

Signing limitations are intentional and explicit: Android and Windows developer builds are not production-signed; macOS apps are ad hoc signed; the iPhone IPA is unsigned. No physical-device battery, thermal, microphone or long-running qualification is claimed.
