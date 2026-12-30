# 0.2.7 execution ledger

## Authoritative baseline

- Remote `main` at start: `8b88a76` ("Use iOS builder IPA filename in staging").
- No v0.2.6 release existed (only v0.2.5 was published). The v0.2.7 docs were historical drafts; `VERSION` was 0.2.6.
- iPhone root cause: `ios/build.sh` emitted `dist/penguru-squad-${version}-iphone-arm64-unsigned.ipa` while the workflow copied a non-versioned `dist/iphone-arm64-unsigned.ipa`. The copy failed ("No such file or directory") and the upload step was never reached, so no IPA artifact ever existed.
- Secondary cause in the workflow copy: the artifact staging path was relative (`dist/...`) while the iOS builder wrote the IPA relative to the repo root, so the staging `test -s` failed even when the builder reported success. Fixed by using an absolute built path (`$(pwd)/dist/...`).

## Work packages

### WP1 — independent iPhone target + manifest release pipeline (`38f62af`)

- New `iPhone ARM64 IPA` job on `macos-26` (`release-iphone-arm64-ipa`), decoupled from Mac DMG.
- `tools/ipa.py` native certification (`lipo`, `vtool`, `plutil`, `otool`, `nm`/`llvm-nm`, `codesign`).
- `tools/release-manifest.json` + `tools/release_manifest.py`: single authoritative manifest, CI short-name → versioned-filename normalization, format/metadata verification, `SHA256SUMS`, `BUILD.txt`, idempotent and non-destructive publication recovery.
- Version-independent `identity` job; release authorized only for the exact `VERSION` tag (push or explicit tag dispatch). Hardcoded v0.2.6 tag/commit-message gate removed.
- DMG staging for both architectures: `PenGuru.app` + `Applications` shortcut + license, UDZO, verify, read-only mount check, architecture, signature and self-check.
- `tests/workflow.py` now exercises the real collect/verify path (not string greps).

### WP2 — identity gate on every build (`c98a50f`)

Every build job `needs: identity`, so version/tag resolution gates the matrix.

### WP3 — documentation and recovery (`bd6858a`)

README/CHANGELOG/RELEASE/SOLIDNESS/EXECUTION for 0.2.7; Android versionCode 10207.

### WP4 — metadata cross-check (`535d43e`, `4ab43eb9`)

RPM/DEB header parsing plus cross-check with `rpm`/`dpkg-deb` when the tool can read the package; fixture-safe fallback.

### WP5 — iPhone certification robustness (`617bf51d`, `2d59d903`, `4f3e7b0`, `a0e0b09`, `8ee52b68`)

Explicit `SystemExit` diagnostics for every IPA check; portable symbol detection; absolute built-IPA path in staging; CI retry loop now correctly propagates real exit codes.
