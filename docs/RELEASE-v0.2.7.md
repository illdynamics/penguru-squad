# PenGuru Squad 0.2.7 developer builds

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

## Why the iPhone IPA was missing in 0.2.6

The iOS builder already produced a genuine `iphoneos` ARM64 app (`ios/build.sh` emitted `dist/penguru-squad-${version}-iphone-arm64-unsigned.ipa`), but the workflow staged a non-versioned `dist/iphone-arm64-unsigned.ipa`, so the upload step failed with "No such file or directory" and no IPA artifact reached the release. 0.2.7 removes that mismatch: the iPhone build is an independent `iPhone ARM64 IPA` job, its output is certified by `tools/ipa.py`, and the manifest normalizes it into the exact release filename.

## Platform notes

- **Android:** debug-signed APK, ARM64 JNI inference and local speech; versionName `0.2.7`, versionCode `10207`.
- **Linux DEB/RPM:** separate native x86_64 packages, verified GGUF support, Python 3.10+ and xdg-utils.
- **Nuxel:** native aarch64 RPM with llama.cpp, Whisper, PenGuru service integration and explicit owner activation. It is not a generic desktop replacement.
- **Windows:** standalone PyInstaller EXE with bundled native runtime and resources; unsigned developer distribution.
- **macOS:** separate Intel and Apple Silicon `.app` bundles inside genuine UDZO DMGs. Each staging directory contains `PenGuru.app`, an `Applications` shortcut and the llama.cpp license; both DMGs are verified, mounted read-only, architecture-checked, signature-checked and self-checked.
- **iPhone:** genuine `iphoneos` ARM64 app in a structurally validated IPA, targeting iOS 16 (iPhone X and newer). Foundation Models are availability-gated; the native GGUF engine is the offline fallback. The IPA is unsigned and needs Apple signing and provisioning (a developer certificate and provisioning profile) before installation; it is not directly installable as published. No physical-device install or inference has been certified here.

Signing limitations are intentional and explicit: Android and Windows developer builds are not production-signed; macOS DMGs are ad hoc signed; the iPhone IPA is unsigned. No physical-device battery, thermal, microphone or long-running qualification is claimed.
