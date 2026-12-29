# PenGuru Squad 0.2.6 developer builds

This release is a developer prerelease with eight platform distributions and one source archive. The authoritative version is `VERSION` (`0.2.6`). Every payload filename is generated from that value.

## Download matrix

| Display name | Release filename |
|---|---|
| Android ARM64 APK | `penguru-squad-v0.2.6-android-arm64.apk` |
| Linux x86_64 DEB | `penguru-squad-v0.2.6-linux-x86_64.deb` |
| Linux x86_64 RPM | `penguru-squad-v0.2.6-linux-x86_64.rpm` |
| Nuxel ARM64 RPM | `penguru-squad-v0.2.6-nuxel-arm64.rpm` |
| Windows x86_64 EXE | `penguru-squad-v0.2.6-windows-x86_64.exe` |
| Mac Intel DMG | `penguru-squad-v0.2.6-mac-intel.dmg` |
| Mac Silicon DMG | `penguru-squad-v0.2.6-mac-silicon.dmg` |
| iPhone ARM64 IPA | `penguru-squad-v0.2.6-iphone-arm64-unsigned.ipa` |
| Source ZIP | `penguru-squad-v0.2.6-source.zip` |

The release also publishes `SHA256SUMS` and `BUILD.txt` (eleven custom assets total). Verify with `sha256sum -c SHA256SUMS` and compare `BUILD.txt` with the tag commit.

## Platform notes

- **Android:** debug-signed APK, ARM64 JNI inference and local speech; versionName `0.2.6`, versionCode `10206`.
- **Linux DEB/RPM:** separate native x86_64 packages, verified GGUF support, Python 3.10+ and xdg-utils; packaging uses equivalent portable functionality.
- **Nuxel:** native aarch64 RPM with llama.cpp, Whisper, PenGuru service integration, user-service lifecycle and explicit owner activation. It is not a generic desktop replacement.
- **Windows:** standalone PyInstaller EXE with bundled native runtime and resources; unsigned developer distribution.
- **macOS:** separate Intel and Apple Silicon `.app` bundles inside genuine UDZO DMGs with Applications shortcut, ad hoc signed unless authorized Developer ID credentials are supplied.
- **iPhone:** genuine `iphoneos` ARM64 app in a structurally validated IPA; unsigned developer build requiring Apple signing/provisioning for installation. Foundation Models are availability-gated; imported GGUF remains the offline fallback.
- **Models:** no model weights are embedded. Import verified GGUF files from the release’s model catalog; large files require sufficient memory and staging space.

Signing limitations are intentional and explicitly reported: Android and Windows developer builds are not production-signed; macOS DMGs are ad hoc signed; the iPhone IPA is unsigned. No physical-device battery, thermal, microphone or long-running qualification is claimed.
