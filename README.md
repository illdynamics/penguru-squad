<p align="center">
  <img src="./penguru-squad-logo.webp" width="520" alt="PenGuru Squad — Local AI Architecture">
</p>

[![CI/CD](https://github.com/illdynamics/penguru-squad/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/illdynamics/penguru-squad/actions/workflows/build.yml)
![Repo Views](https://komarev.com/ghpvc/?username=illdynamics-penguru-squad&label=Repo+Views&color=blue)

# PenGuru Squad 0.2.4

**Developer candidate** · [Execution ledger](docs/EXECUTION-v0.2.4.md)

Import the extracted project directory, including .github. Generated packages live under dist and are excluded from Git. Run the workflow on main before tagging. Keep the Pixel installation intact. An unsigned IPA requires provisioning and signing.
PenGuru routes local requests between ChatBird and CodeBird. This export includes the recovered Pixel app, the native Nuxel integration, desktop launchers and an iPhone client. The clients differ in how they generate answers.

| Target | Output | Inference |
| --- | --- | --- |
| Android API 26+ | Debug APK, arm64-v8a and x86_64 | Original rule-based local responses, optional Nuxel connection and native speech |
| Nuxel on Fedora ARM64 | Separate aarch64 RPM | Signed GGUF packages with llama.cpp, MiniLM router, Whisper and optional Piper |
| Debian / Ubuntu x86_64 | DEB | Local rules or two local llama-server instances |
| Fedora x86_64 | RPM | Same desktop client |
| Windows x86_64 | EXE in ZIP | Same desktop client |
| macOS Intel and Apple Silicon | Separate .app ZIPs | Same desktop client |
| iPhone ARM64 | Unsigned IPA | Local rules or Apple’s on-device model on supported systems |

Model weights, account credentials and signing keys are excluded. The build jobs create developer packages. See [the port and verification report](docs/PORT-v0.2.md) for what has actually run.

## Build and release

`VERSION` is the release source of truth (`0.2.4`). The Android manifest uses the matching version code (`10204`), while scripts and workflow artifact names derive their version from `VERSION`.

Keep the hidden .github directory when importing this folder into Git. No Nuxel checkout, Gradle project, saved Android keystore or Git submodule is required. The branch should be main.

The [workflow](.github/workflows/build.yml) builds on main pushes, pull requests, manual dispatch and version tag pushes. Manual dispatch produces artifacts only. A matching tag push creates a GitHub prerelease with checksums after every job succeeds. The release job needs contents write access. Other jobs use read access. Example for an empty remote, after reviewing the files:

```sh
git init -b main
git add .
git commit -m "PenGuru Squad v0.2.4"
git remote add origin https://github.com/illdynamics/penguru-squad.git
git push -u origin main
# After the main build passes, publish a prerelease with:
git tag v0.2.4
git push origin v0.2.4
```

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

The original 0.9.11-beta APK is under android/reference. The v0.2.4 build compiles all 11 Java files with javac and D8. It stages the recovered web files from android/assets/public and bundles the two prebuilt whisper.cpp engines. The Java sources live in android/penguru-squad/src. Edit the Android web files separately from the native Nuxel UI under pwa.

```sh
sdkmanager "platforms;android-35" "build-tools;35.0.0"
bash android/penguru-squad/scripts/build-apk.sh
python3 tests/android.py dist/android/penguru-squad-debug.apk
```

Set ANDROID_HOME and JAVA_HOME for local builds. The APK comparison test pins the recovered payload. An intentional Android asset update requires reviewing that baseline. Version code 10204 exceeds the Pixel build's 911. CI generates a temporary debug certificate. Android requires the original certificate for an in-place update. Keep the existing Pixel installation and data intact. Use a separate test environment for differently signed builds. Android system speech services may use a network connection. Review microphone, storage and battery permissions before enabling background features.

## Nuxel ARM64

The native tree is an overlay for a phone already running Nuxel. The shared Settings HTML and registry in this repository are merge fragments. Do not copy them onto the full OS tree. Use the installer.

The ARM runner builds pinned llama.cpp and whisper.cpp, the C worker and a Fedora-compatible RPM. The RPM stages everything under /usr/share/penguru-squad-nuxel and installs an activation command. RPM installation alone leaves the live bridge and workloads untouched.

1. Check that the Nuxel launcher, PWA host, HTTP bridge, systemd and inet group are present. The existing /opt/nuxel-penguru-venv/bin/python3 environment needs cryptography, numpy, onnxruntime and tokenizers. The existing trusted /etc/nuxel/penguru/manifest-pubkey.pem must match the packaged owner key. No enrollment or trust replacement happens automatically.
2. Install the aarch64 package on the phone and turn PenGuru off in Settings. Run the following on the phone as root when a bridge restart is acceptable.

```sh
dnf install ./penguru-squad-nuxel-0.2.4-1.aarch64.rpm
penguru-nuxel-apply
```

3. Save the printed receipt. The installer copies runtime files to a dedicated directory, merges Settings and the registry, and restarts the HTTP bridge. Existing manifests, keys and models are preserved. Check them if they differ from the packaged revisions. See [service instructions](services/nuxel-penguru/README.md) for a source-only install using existing runtime libraries. To roll back, use the receipt with the staged services/nuxel-penguru/tools/rollback-device.py before removing the RPM.
4. Launch through Nuxel, enable PenGuru, review licenses and install the four core packages (about 5.66 GB plus a 1 GiB reserve). Choose Whisper tiny.en in Beak settings for the included speech runtime. The historical default Qwen ASR requires a separate provisioned backend. For Piper, install an approved voice with its configuration and the binary at the paths in services/nuxel-penguru/voice/tts.py.
5. For hands-free use, enable continuous listening in Beak, then explicitly start a session. Say “Penguru code …” or “Penguru chat …” each turn. The microphone closes during processing and talkback. Say “Penguru stop”, tap End, or hide the app to finish. Captures are limited to ten seconds. Background listening remains specific to Android.

## Desktop and iPhone

Run the desktop client from source with `python3 portable/build.py && python3 portable/desktop.py`. The desktop launcher opens a private loopback URL in the default browser. It exits after an hour without HTTP requests. Reopen the launcher to start a new session. Drafts and replies remain in the page. Stop discards the pending response, although the local model may finish the request. Linux packages use Python and xdg-utils. Build with `bash packaging/linux.sh deb` or `bash packaging/linux.sh rpm` on x86_64 with dpkg-deb or rpmbuild installed. Windows and macOS package Python with PyInstaller.

For neural desktop replies, launch your own compatible llama-server instances with verified local files, then select Local llama-server. The two ports are fixed and loopback-only.

```sh
llama-server -m /path/to/chatbird.gguf --host 127.0.0.1 --port 8081
# In another terminal
llama-server -m /path/to/codebird.gguf --host 127.0.0.1 --port 8082
```

The iPhone client bundles the portable UI inside WKWebView. On a Mac with Xcode and the iPhone SDK, run `bash ios/build.sh`. The IPA targets iOS 16+ and requires signing and provisioning before use. Neural responses require the Foundation Models framework, a compatible Apple Intelligence device and an available system model. Both bird roles use the same Apple model. Built-in rules work independently. Desktop and iPhone are initial clients with typed routing and optional local read-aloud. They do not include the full Android microphone service, model manager or Nuxel system actions.

## Source and licenses

Nuxel source retains the included MIT license. The separate whisper.cpp license is under android/penguru-squad/jniLibs. Native runtime builds include upstream license files. Check each model's terms before downloading. The archived reports, research and prompts in docs are historical material. Current commands are in this README and the workflow.
