# Historical recovery notes — original paths below predate v0.2

This directory is a **resurrection snapshot** of the PenGuru Squad Android APK
subsystem that was developed on a feature branch of `illdynamics/nuxel` and
later disappeared from the repository's branch list (the branch was cleaned up
or never merged). Everything here was recovered from the object database of the
local clone at `~/x/nuxel` on 2026-12-29.

## Source commit

- **Repository:** `https://github.com/illdynamics/nuxel.git`
- **Commit:** `293fe57eff317056eaf0fc3520613480ab56825e`
  ("fix(android): require penguru every turn and filter non-speech")
- **Branch (as reported by the commit's own apk-report.md):**
  `feat/android-penguru-squad`
- **Preserved tag in nuxel:** `branchageddon/20261227/pr-160-293fe57eff317056eaf0fc3520613480ab56825e`
- **Date:** 2026-11-24 18:26:48 +0100
- **Nuxel version at tip:** `v0.9.11-beta`
- **APK:** `dist/android/penguru-squad-debug.apk`
- **APK SHA-256:** `65c5e3fa52eb9b44ead38d970936a3910a25a99d7830d11807670f5304453bf7`
- **Package:** `org.nuxel.penguru` — versionCode 911, versionName `0.9.11-beta`

## Commit chain (20 commits, `175bfec8..293fe57e`)

```
293fe57e fix(android): require penguru every turn and filter non-speech
871e5222 fix(android): speak background wake replies natively
3e839240 fix(android): deliver background wake commands to the live page
b2cf957b feat(android): bulk model downloads and talkback by default
18c6ff2f feat(android): speak wake replies from the background service
8ff6532d feat(android): wake commands in every mode and repair SonarBird
de342dca fix(android): record speech locally from the first mic tap
03d22cda fix(android): bundle whisper fallback and repair silero download
80da5b6b docs(android): update 0.9.6 quickstart checksum
22805e47 fix(android): clear held transcript when the mic closes
afc5bde7 feat(android): adaptive voice endpointing and tap-to-send
bed5f16b fix(android): keep wake listening live and recover dictation
7a205001 feat(android): add talkback, conversation mic and quiet wake hand-off
7a33a80b fix(android): serialize SonarBird and in-app microphone hand-off
e1133442 fix(android): background downloads, wake-word speech and reinstall reuse
2b9038c6 fix(android): reliable mic, auto-send and background Penguru listening
08646c50 fix(android): repair tiny.en downloads, system-bar insets and voice
b9c0c523 feat(android): run PenGuru standalone on-device
4aded8d0 feat(android): ship PenGuru Squad APK build and install quickstart
fc0cbc1c feat(android): package PenGuru Squad APK with all settings in-app
```

Base: `175bfec8` ("Merge branch 'main' into feat/png", the `feat/png` tip
before the APK work was stacked on it).

## What is in `upstream-snapshot/`

Byte-for-byte `git archive 293fe57e` of every PenGuru-related path found in the
nuxel tree, kept as the unmodified ground truth for diffing/porting. The
top-level directories are a lightly re-organised copy of it:

| Top-level path | Origin at `293fe57e` | Notes |
|---|---|---|
| `android/penguru-squad/` | `android/penguru-squad/` | Java sources, manifest, resources, `scripts/build-apk.sh`, `scripts/stage-web.sh` |
| `pwa/nuxel-apps/penguru/` | `pwa/nuxel-apps/penguru/` | Standalone-capable PWA: `local-engine.js`, `model-library.js`, `talkback.js`, `download-confirm.js`, tests |
| `pwa/nuxel-common/` | `pwa/nuxel-common/` | shared bridge/theme JS used by the staged APK web assets |
| `services/nuxel-penguru/` | `services/nuxel-penguru/` | Nuxel built-in AI subsystem (Python service, model store, schedulers, SonarBird) |
| `services/penguru_api.py` | `services/nuxel-bridge/src/penguru_api.py` | bridge API used by the optional host-connection mode |
| `services/test-security-g0.py` | `services/nuxel-bridge/test-security-g0.py` | G0 bridge security gate test |
| `dist/android/` | `dist/android/` | prebuilt debug APK + `SHA256SUMS` |
| `assets/` | `assets/nuxel-penguru-squad.png` | bundled launcher/splash art referenced by `stage-web.sh` |
| `docs/penguru-squad/` | `penguru-squad/` | Dual-Runtime Implementation Guide v1.1, phase prompts 0–7, kickstart, research |
| `prompts/a57-android-apk/` | `prompts/NUXEL-A57-...APK-UBERPROMPT.md`, `prompts/phase-4-sonarbird-and-squad.md` | A57 APK build uberprompt + sonarbird/squad phase prompt |
| `reports/` | `apk-report.md`, `reports/PENGURU-*` | APK port verification report + upstream nuxel acceptance reports |

## Local changes made for the standalone repo

1. `VERSION` (`v0.9.11-beta`) added so `build-apk.sh` resolves the version
   exactly as it did in nuxel.
2. `.gitignore` for build outputs.

The PWA keeps the canonical nuxel path `pwa/nuxel-apps/penguru`, so both
`stage-web.sh` and `build-apk.sh` run unmodified against this layout.

Everything else is untouched upstream content.

## Notes on the "swamped" state

- The 20 APK commits exist **only** in the local nuxel object database as a
  side chain. `git branch -a --contains 293fe57e` returns nothing; the only
  ref is the `branchageddon/...` tag.
- `android/` does **not** exist on nuxel `main` (or any current worktree
  branch). `feat/png` (842342fe) is the merged PWA baseline, without any of the
  APK work.
- In nuxel `main`, the PenGuru PWA is older/minimal (`pwa/nuxel-apps/penguru`:
  no `local-engine.js`, no `model-library.js`, no `talkback.js`, no
  `download-confirm.js`; `voice.js`/`penguru.js` are different). `services/nuxel-penguru`
  in `main` is also different from the snapshot (18 files differ, ~590 lines).
- There is no Android workflow in nuxel's `.github/workflows/release.yml` —
  the APK was built by hand with `android/penguru-squad/scripts/build-apk.sh`.
- No other local `~/x` checkout contains the APK sources; the only other `.apk`
  files on disk belong to `snekbyte`.

## Porting back to Nuxel

The APK delta versus the nuxel variant is exactly:

- `android/penguru-squad/**` (32 files, ~8k lines Java + shell)
- `pwa/nuxel-apps/penguru/{local-engine.js,model-library.js,talkback.js,download-confirm.js,test-*.mjs}`
- `pwa/nuxel-apps/penguru/{penguru.js,voice.js,index.html,penguru.css,app.json,manifest.json}` (heavily modified)
- `apk-report.md`, `prompts/NUXEL-A57-...`, `dist/android/*`
- `services/nuxel-penguru` incidental changes (18 files)

Use `git diff 293fe57e main -- <path>` in `~/x/nuxel` to compare against the
current nuxel variant.
