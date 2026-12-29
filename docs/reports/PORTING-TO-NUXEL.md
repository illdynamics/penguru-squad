# Porting the APK improvements back to Nuxel

The APK branch (`293fe57e`) sits 20 commits ahead of `feat/png` (`842342fe`,
which is the merged PWA baseline at `175bfec8`). Nuxel `main` (`cc058d93`) still
carries the older built-in PenGuru. Below is the exact file-level delta between
the APK tip and nuxel `main`, measured on 2026-12-29.

Run from `~/x/nuxel` (the commit is still in the local object database):

```sh
git diff --stat 293fe57e main -- android pwa/nuxel-apps/penguru services/nuxel-penguru
```

## A. `android/penguru-squad/` — new, absent from nuxel `main`

Everything under `android/` (32 files) must be ported as-is:

```sh
git archive 293fe57e android | tar -x -C <nuxel>
```

Contains: `AndroidManifest.xml`, 11 Java sources (`MainActivity`,
`WakeWordService`, `WhisperRecognizer`, `TalkbackEngine`, `VoiceCommandRouter`,
`VoiceActivityDetector`, `VoiceSettings`, `NativeReply`, `PenGuruStorage`,
`DownloadService`, `BootReceiver`), `res/`, `jniLibs/` (whisper.cpp arm64-v8a
+ x86_64 `libwhisper-cli.so`), `scripts/build-apk.sh` + `scripts/stage-web.sh`.

Also copy: `dist/android/{penguru-squad-debug.apk,SHA256SUMS}`,
`apk-report.md`, `assets/nuxel-penguru-squad.png`,
`prompts/NUXEL-A57-OPERATION-SNAKEPWN-6000-ANDROID-APK-UBERPROMPT.md`.

## B. `pwa/nuxel-apps/penguru/` — newer APK-branch variant

Files that exist only on the APK branch (port these wholesale):

| File | Lines | What it is |
|---|---|---|
| `local-engine.js` | 854 | on-device engine replacing the `penguru` RPC namespace |
| `model-library.js` | 426 | in-app model library with download controls |
| `talkback.js` | 194 | native TextToSpeech talkback bridge |
| `download-confirm.js` | 137 | download confirmation UI |
| `test-voice.mjs` | 177 | voice state-machine harness |
| `test-downloads.mjs` | 36 | download/talkback defaults harness |

Files heavily modified on the APK branch (diff against `main` before porting):

| File | Delta (`293fe57e` → `main`) |
|---|---|
| `penguru.js` | 887 lines changed (APK branch is the standalone-capable one) |
| `voice.js` | 815 lines changed (adaptive endpointing, wake hand-off) |
| `index.html` | 223 lines changed |
| `app.json`, `manifest.json`, `penguru.css` | small/medium changes |
| `icons/penguru-192.png`, `icons/penguru-512.png` | only on `main` — keep them |

Suggested approach: take the APK branch's copies of the modified files, keep
`icons/` from `main`, then run the two Node tests plus `node --check`.

## C. `services/nuxel-penguru/` — 18 files differ

The APK branch also carries incidental service changes (download guards, model
registry, speech/tts, `tools/mint-android-token.py` removed). Inspect with:

```sh
git diff 293fe57e main -- services/nuxel-penguru
```

Key ported items from the APK branch that `main` lacks:

- `tools/mint-android-token.py` was **removed** on the APK branch (the mobile
  client no longer needs a Nuxel host token); `install-device.py` was adapted.
- `voice/speech.py`, `voice/tts.py` extended (speech backend for talkback).
- `model_store/` download guard fixes (`fix(penguru): share model controls and
  guard cancelled downloads`, `e536cf8c`).

## D. Not needed for the APK

- `penguru-squad/` docs (Dual-Runtime Implementation Guide v1.1 + phase 0–7)
  — already in nuxel `main`, unchanged.
- `pwa/nuxel-common/` bridge/theme files — already in `main`.

## Verification gates after porting

```sh
node --check pwa/nuxel-apps/penguru/*.js
node pwa/nuxel-apps/penguru/test-downloads.mjs
node pwa/nuxel-apps/penguru/test-voice.mjs
python3 services/nuxel-penguru/tests/test_registry.py
python3 services/nuxel-penguru/tests/test_routing.py
python3 services/nuxel-penguru/tests/test_worker_protocol.py
python3 services/nuxel-penguru/tests/test_downloader.py
python3 services/nuxel-bridge/test-security-g0.py
./android/penguru-squad/scripts/build-apk.sh
```

Physical device acceptance (microphone/wake) is the remaining manual gate.
