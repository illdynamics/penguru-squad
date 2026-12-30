<p align="center">
  <img src="./penguru-squad-logo.png" width="520" alt="PenGuru Squad — Local AI Architecture">
</p>

[![CI/CD](https://github.com/illdynamics/penguru-squad/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/illdynamics/penguru-squad/actions/workflows/build.yml)
![Repo Views](https://komarev.com/ghpvc/?username=illdynamics-penguru-squad&label=Repo+Views&color=blue)

# PenGuru Squad 0.2.7

**[Published developer prerelease](https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.7)** · [Release notes](docs/RELEASE-v0.2.7.md) · [Verification](docs/SOLIDNESS-CERTIFICATION-v0.2.7.md) · [Execution ledger](docs/EXECUTION-v0.2.7.md)

Import the extracted project directory, including .github. Generated packages live under dist and are excluded from Git. Run the workflow on main before tagging. Keep the Pixel installation intact. An unsigned IPA requires provisioning and signing.
PenGuru routes local requests between ChatBird and CodeBird. This export includes the recovered Pixel app, the native Nuxel integration, desktop launchers and an iPhone client. The clients differ in how they generate answers.

| Target | Output | Inference |
| --- | --- | --- |
| Android API 26+ | [penguru-squad-v0.2.7-android-arm64.apk](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-android-arm64.apk) (arm64 build; debug-signed) | Rules and native speech on both ABIs, optional verified GGUF on ARM64, optional Nuxel bridge |
| Nuxel on Fedora ARM64 | [penguru-squad-v0.2.7-nuxel-arm64.rpm](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-nuxel-arm64.rpm) (aarch64) | Signed GGUF packages with llama.cpp, MiniLM router, Whisper and optional Piper |
| Debian / Ubuntu x86_64 | [penguru-squad-v0.2.7-linux-x86_64.deb](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-linux-x86_64.deb) (amd64) | Local rules, verified GGUF or external llama-server |
| Fedora x86_64 | [penguru-squad-v0.2.7-linux-x86_64.rpm](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-linux-x86_64.rpm) (x86_64) | Local rules, verified GGUF or external llama-server |
| Windows x86_64 | [penguru-squad-v0.2.7-windows-x86_64.exe](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-windows-x86_64.exe) (AMD64) | Local rules, verified GGUF or external llama-server |
| macOS Intel x86_64 | [penguru-squad-v0.2.7-mac-intel.dmg](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-mac-intel.dmg) | Local rules, verified GGUF or external llama-server |
| macOS Apple Silicon arm64 | [penguru-squad-v0.2.7-mac-silicon.dmg](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-mac-silicon.dmg) | Local rules, verified GGUF or external llama-server |
| iPhone ARM64 IPA | [penguru-squad-v0.2.7-iphone-arm64-unsigned.ipa](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-iphone-arm64-unsigned.ipa) | Local rules and verified GGUF on iOS 16+. The published build excludes Foundation Models. |

[Source ZIP](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-source.zip) · [SHA256SUMS](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/SHA256SUMS) · [Build record](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/BUILD.txt)

Model weights, account credentials and signing keys are excluded. The build jobs create developer packages. See the [historical audit](docs/AUDIT.md) and [dependency inventory](docs/DEPENDENCIES-v0.2.7.txt).

## Build and release

`VERSION` is the release source of truth (`0.2.7`). The Android manifest uses the matching version code (`10207`), while scripts and workflow artifact names derive their version from `VERSION`.

Keep the hidden .github directory when importing this folder into Git. No Nuxel checkout, Gradle project, saved Android keystore or Git submodule is required. The branch should be main.

The [workflow](.github/workflows/build.yml) builds on main, PRs, manual dispatches and version tags. `VERSION` is the only source of the release number: a dedicated Release Identity job derives the tag (`v` + `VERSION`) and the release authorization. All nine payloads are built by independent jobs (including a dedicated **iPhone ARM64 IPA** job) and certified in a separate read-only Release Integrity job that normalizes the CI artifacts through `tools/release-manifest.json` and writes `SHA256SUMS` and `BUILD.txt`. Publication runs only for the exact tag that matches `VERSION` on the built commit, or an explicitly authorized tag dispatch. Existing releases are verified rather than overwritten, and the published eleven assets are downloaded and re-verified. Ordinary branches and commits cannot publish.

Local checks use Python 3.12, Node 22+, Bash and JDK 17+.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install cryptography pyyaml
bash tests/check.sh
bash tests/java.sh
python tests/workflow.py
# Optional Chromium test with a simulated microphone and launcher transport
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py
```

## Android

The original 0.9.11-beta APK is under android/reference. The build compiles generated copies of the 11 recovered Java classes plus LocalGguf. The integration points are in android/local/stage.py. It stages the recovered web files from android/assets/public and bundles the two prebuilt whisper.cpp engines. The Java sources live in android/penguru-squad/src. Edit the Android web files separately from the native Nuxel UI under pwa.

```sh
# Linux host with CMake, Git, make, JDK 17, zip and Android command-line tools
sdkmanager "platforms;android-35" "build-tools;35.0.0" "ndk;27.2.12479018"
export ANDROID_NDK_HOME="$ANDROID_HOME/ndk/27.2.12479018"
bash android/local/build.sh "$HOME/penguru-llama-source"
bash android/penguru-squad/scripts/build-apk.sh
python3 tests/android.py dist/android/penguru-squad-debug.apk
```

Set ANDROID_HOME and JAVA_HOME for local builds. The APK comparison test pins the recovered payload. An intentional Android asset update requires reviewing that baseline. Version code 10207 exceeds the Pixel build's 911. CI generates a temporary debug certificate. Android requires the original certificate for an in-place update. Keep the existing Pixel installation and data intact. Use a separate test environment for differently signed builds. Android system speech services may use a network connection. Review microphone, storage and battery permissions before enabling background features.

On an ARM64 phone choose **On this phone** in Connection, then **Import verified GGUF**. Pick a [supported model](docs/RELEASE-v0.2.4.md#android-models) and wait for verification. Select SmolLM2 for both roles or import both larger files for separate ChatBird and CodeBird generation. Built-in rules remain the default. ASK and SYSTEM still use deterministic handling. The optional Nuxel connection is independent.

## Nuxel ARM64

The native tree is an overlay for a phone already running Nuxel. The shared Settings HTML and registry in this repository are merge fragments. Do not copy them onto the full OS tree. Use the installer.

The ARM runner builds pinned llama.cpp and whisper.cpp, the C worker and a Fedora-compatible RPM. The RPM stages everything under /usr/share/penguru-squad-nuxel and installs an activation command. RPM installation alone leaves the live bridge and workloads untouched.

1. Check that the Nuxel launcher, PWA host, HTTP bridge, systemd and inet group are present. The existing /opt/nuxel-penguru-venv/bin/python3 environment needs cryptography, numpy, onnxruntime and tokenizers. The existing trusted /etc/nuxel/penguru/manifest-pubkey.pem must match the packaged owner key. No enrollment or trust replacement happens automatically.
2. Install the aarch64 package on the phone and turn PenGuru off in Settings. Run the following on the phone as root when a bridge restart is acceptable.

```sh
dnf install ./penguru-squad-v0.2.7-nuxel-arm64.rpm
penguru-nuxel-apply
```

3. Save the printed receipt. The installer copies runtime files to a dedicated directory, merges Settings and the registry, and restarts the HTTP bridge. Existing manifests, keys and models are preserved. Check them if they differ from the packaged revisions. See [service instructions](services/nuxel-penguru/README.md) for a source-only install using existing runtime libraries. To roll back, use the receipt with the staged services/nuxel-penguru/tools/rollback-device.py before removing the RPM.
4. Launch through Nuxel, enable PenGuru, review licenses and install the four core packages (about 5.66 GB plus a 1 GiB reserve). Choose Whisper tiny.en in Beak settings for the included speech runtime. The historical default Qwen ASR requires a separate provisioned backend. For Piper, install an approved voice with its configuration and the binary at the paths in services/nuxel-penguru/voice/tts.py.
5. For hands-free use, enable continuous listening in Beak, then explicitly start a session. Say “Penguru code …” or “Penguru chat …” each turn. The microphone closes during processing and talkback. Say “Penguru stop”, tap End, or hide the app to finish. Captures are limited to ten seconds. For a separate opt-in background session, see the [Nuxel user service](services/nuxel-penguru/README.md#background-voice-session).

## Desktop and iPhone

For embedded GGUF first build the library with `python3 portable/native/build.py` using Git, CMake and a C++17 toolchain. Run the desktop client from source with `python3 portable/build.py && python3 portable/desktop.py`. The desktop launcher opens a private loopback URL in the default browser. It exits after an hour without HTTP requests. Reopen the launcher to start a new session. Drafts and replies remain in the page. Stop discards the pending response, although the local model may finish the request. Linux packages use Python and xdg-utils. Build with `bash packaging/linux.sh deb` or `bash packaging/linux.sh rpm` on x86_64 with dpkg-deb or rpmbuild installed. Windows and macOS package Python with PyInstaller.

For neural desktop replies, import a verified GGUF in Beak or launch your own compatible llama-server instances with verified local files, then select Local llama-server. The two llama-server ports are fixed and loopback-only.

```sh
llama-server -m /path/to/chatbird.gguf --host 127.0.0.1 --port 8081
# In another terminal
llama-server -m /path/to/codebird.gguf --host 127.0.0.1 --port 8082
```

The iPhone model library supports confirmed removal and verified replacement. GGUF responses stream into the current conversation. Assistant, engine, model selection and playback preferences survive restart. Export conversations before closing the app. Listening requires fresh consent on launch.

The iPhone client bundles the portable UI inside WKWebView. On a Mac with Xcode and the iPhone SDK, run `bash ios/build.sh`; `tools/ipa.py` then certifies the IPA with `lipo`, `vtool`, `plutil`, `otool` and `codesign`. The IPA targets iOS 16+ (iPhone X and newer) and is an unsigned developer build: it requires Apple signing and provisioning before it can be installed on a device. It is not directly installable as published. The published IPA uses Xcode 16.4 and the iOS 18.5 SDK. Its Apple model option reports unavailable. To compile that optional path, rebuild from source with the iOS 26 SDK. Apple system-model responses require the Foundation Models framework, a compatible Apple Intelligence device and an available system model. Both bird roles use the same Apple model. Built-in rules work independently. Desktop and iPhone support typed routing, foreground voice on compatible systems, local read-aloud and text export. They do not include the full Android microphone service, model manager or Nuxel system actions.

## Source and licenses

Nuxel source retains the included MIT license. The separate whisper.cpp license is under android/penguru-squad/jniLibs. Native runtime builds include upstream license files. Check each model's terms before downloading. The archived reports, research and prompts in docs are historical material. Current commands are in this README and the workflow.
