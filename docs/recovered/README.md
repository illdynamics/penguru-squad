# PenGuru Squad — Resurrected Repository

Standalone extraction of the **PenGuru Squad Android APK subsystem** recovered
from an orphaned feature branch of `illdynamics/nuxel`.

- **Snapshot commit:** `293fe57e` (nuxel `v0.9.11-beta`, 2026-11-24)
- **APK:** `dist/android/penguru-squad-debug.apk` (`org.nuxel.penguru`, 0.9.11-beta)
- **APK SHA-256:** `65c5e3fa52eb9b44ead38d970936a3910a25a99d7830d11807670f5304453bf7`
- **Provenance:** see [`PROVENANCE.md`](PROVENANCE.md) — full commit chain and
  what was taken from where.

## Layout

```
android/penguru-squad/   Standalone Android app (no Gradle): Java sources,
                         manifest, res/, jniLibs (whisper.cpp), build scripts
pwa/nuxel-apps/penguru/  PenGuru PWA with on-device engine (local-engine.js,
                         model-library.js, talkback.js, download-confirm.js)
pwa/nuxel-common/        Shared bridge/theme JS staged into APK assets
services/nuxel-penguru/  Nuxel built-in AI subsystem (Python: model store,
                         scheduler, SonarBird, runtime adapters, systemd units)
services/                penguru_api.py bridge endpoint + G0 security test
dist/android/            Prebuilt APK + SHA256SUMS
assets/                  nuxel-penguru-squad.png (bundled splash/icon)
docs/penguru-squad/      Dual-Runtime Implementation Guide v1.1 + phase 0–7
                         prompts + kickstart + research
prompts/a57-android-apk/ A57 Android-APK uberprompt + sonarbird/squad prompt
reports/                 APK port verification report + upstream nuxel reports
upstream-snapshot/       Byte-for-byte `git archive 293fe57e` of all paths
```

## Build the APK

Prerequisites (on any host):

- JDK 17+ (`JAVA_HOME` or `javac` on PATH)
- Android SDK **platform 35** and **build-tools 35.0.0** (`ANDROID_SDK_ROOT`)
- `curl`, `unzip`, `zip`

```sh
export ANDROID_SDK_ROOT=/path/to/android-sdk
./android/penguru-squad/scripts/build-apk.sh
# -> dist/android/penguru-squad-debug.apk
# -> dist/android/SHA256SUMS
```

`build-apk.sh` invokes `scripts/stage-web.sh`, which copies
`pwa/nuxel-apps/penguru/` + `pwa/nuxel-common/` +
`assets/nuxel-penguru-squad.png` into `android/penguru-squad/assets/public/`
(generated, never edit).

Install: `adb install -r dist/android/penguru-squad-debug.apk`

Porting back to nuxel: see [`reports/PORTING-TO-NUXEL.md`](reports/PORTING-TO-NUXEL.md)
for the exact file-level delta and checklist.

## What the APK is

Since `0.9.0-beta` the app runs without a Nuxel host: a bundled
`local-engine.js` implements the `penguru` RPC verbs on-device and delegates
Android-only work to the `NuxelAndroid` bridge in `MainActivity`. It includes:

- direct Hugging Face model downloads to `Download/PenGuru` (or app storage),
- foreground-service installers for llama.cpp / ONNX Runtime / Whisper,
- bundled whisper.cpp dictation (`jniLibs/*/libwhisper-cli.so`),
- microphone foreground service with "Penguru" wake word (SonarBird),
- native TextToSpeech talkback, adaptive endpointing, tap-to-send,
- Android 15 / API 35 verification, debug signing (v2+v3).

See `reports/apk-report.md` for the full verification log and
`android/penguru-squad/README.md` for operational detail.

## Running the PWA / tests locally

```sh
node --check pwa/nuxel-apps/penguru/*.js
node pwa/nuxel-apps/penguru/test-downloads.mjs
node pwa/nuxel-apps/penguru/test-voice.mjs
python3 services/nuxel-penguru/tests/test_registry.py
python3 services/nuxel-penguru/tests/test_routing.py
python3 services/nuxel-penguru/tests/test_worker_protocol.py
python3 services/nuxel-penguru/tests/test_downloader.py
```

Note: `test_installation.py` also exercises the settings panel merge against
`pwa/nuxel-apps/settings/index.html`, which lives in the full nuxel tree (it is
not part of this subsystem) — 5/6 tests pass here, the 6th fails only on that
missing sibling file.

## Relationship to Nuxel

The nuxel `main` branch carries the **built-in** PenGuru variant (Python
service + older PWA). This repo carries the **APK branch** variant which went
20 commits further on top of `feat/png`. To port the APK improvements back:

```sh
cd ~/x/nuxel
git diff 293fe57e main -- android pwa/nuxel-apps/penguru services/nuxel-penguru
```

The exact file-level delta is listed in `PROVENANCE.md`.
