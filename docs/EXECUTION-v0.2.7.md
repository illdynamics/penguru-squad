# 0.2.7 execution ledger

Starting point: `8b88a76` (main). Root cause of the missing iPhone IPA: the iOS builder emitted `dist/penguru-squad-${version}-iphone-arm64-unsigned.ipa` while the workflow copied a non-versioned `dist/iphone-arm64-unsigned.ipa`, so the upload step failed and no IPA reached the release. The IPA itself compiled and passed a structural zip check.

## Completed work

- `38f62af` — independent **iPhone ARM64 IPA** job; manifest-driven artifact normalization and verification (`tools/release-manifest.json`, `tools/release_manifest.py`); `tools/ipa.py` native IPA certification; version-independent Release Identity gate; DMG staging for both architectures; `tests/workflow.py` end-to-end artifact-collection regression; version bump to 0.2.7.
- `c98a50f` — all build jobs gated on the Release Identity output.

## Local test evidence

- `bash tests/check.sh` — PASS
- `python3 tests/workflow.py` — PASS (manifest, collection, gate, iPhone job, DMG staging)
- `python3 tests/recovery.py` — PASS (version 0.2.7, versionCode 10207)
- `bash ios/build.sh` — PASS (local macOS 15, Xcode 26.2, iphoneos26.2 SDK)
- `python3 tools/ipa.py dist/penguru-squad-0.2.6-iphone-arm64-unsigned.ipa 0.2.6` — PASS (unsigned developer build accepted)

## CI

See https://github.com/illdynamics/penguru-squad/actions for exact run URLs for main and the v0.2.7 tag.
