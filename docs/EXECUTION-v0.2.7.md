# 0.2.7 execution ledger

## Historical baseline from earlier work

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

## Reconciliation at 842a4255b134ae1345197b305159bb81a27a1af7

Remote main already had VERSION 0.2.7. Only v0.2.5 was published, including its IPA. No v0.2.6 tag or release. The earlier staging diagnosis above is superseded. [Run 52663679856](https://github.com/illdynamics/penguru-squad/actions/runs/52663679856) staged 2,080,482 bytes and certification then requested a different path with an extra v. [Run 52673339787](https://github.com/illdynamics/penguru-squad/actions/runs/52673339787) failed hosted runner acquisition before any iPhone step. Downloaded its seven platform artifacts and source for inspection.

Certify the upload path directly. Added app icons, project license, archive and signing checks. Local Xcode 26.2 iphoneos 26.2 on arm64 passed bash ios/build.sh and python3 tools/ipa.py on the resulting 0.2.7 IPA (unsigned, iOS 16). No usable signing identity or installed simulator runtime. tests/workflow.py, tests/check.sh and tests/portable_inference.py passed (two 31-byte responses). Collection and publication still require repair.

### Collection after 28559e1

[First repair run](https://github.com/illdynamics/penguru-squad/actions/runs/52703425516). Both DMGs actually uploaded with mac-mac prefixes. Integrity compared v-prefixed VERSION to bare VERSION, then would have deleted its inputs. Separate artifact directories now preserve origin and reject extra, duplicate or linked files. Fixed compressed DEB control parsing, source commit validation, Windows version resources and tag ancestry. tests/workflow.py passed, as did a local collect/verify exercise with downloaded baseline packages and the local IPA (test only, never for publication). Both Playwright suites passed after installing Chromium.

### Publication after 8c3898f

The iPhone job in 52703425516 passed and uploaded the IPA. Publisher now uploads qualified paths into a draft, downloads and hashes assets before publication, and only fills absent names after comparing all existing bytes. .venv/bin/python tests/workflow.py passed draft creation, repeat publication, IPA repair and checksum conflict scenarios. [Collection push](https://github.com/illdynamics/penguru-squad/actions/runs/52703665367).

### Mobile parity after ec08daa

Added a synchronous native streaming API retaining the original pg_generate ABI. iPhone copies UTF-8 prefixes into ticket-scoped text nodes, supports confirmed model removal and saves non-listening preferences. No transcript is persisted. Rebuilt iOS and host libraries. tests/native_stream.py with verified Apache-2.0 SmolLM2 Q4_K_M ran 24 full stream, cancellation and bad-file rejection cycles plus final recovery in 13.478 s. tests/check.sh and tests/portable_browser.py passed. Physical WebKit behavior remains untested.

### Qualification after 5688e93

The initial iPhone repair run passed all builds then failed at the v-prefixed VERSION comparison. Superseded intermediate runs 52703665367, 52703809196 and 52704049170 were cancelled. Extended the independent gate to parse Mach-O load commands and check unsigned status, permissions, resources and manifest digest. Added real Linux ARM64 worker testing to the Nuxel job because Darwin has no Linux seccomp. Local tests/check.sh, tests/workflow.py and both Playwright suites passed. Reproduced Darwin's process-wide resolver socket with socket.getfqdn alone and initialized it before measuring. PENGURU_CYCLES=5000 python tests/endurance.py took 29.960 seconds with 32 simultaneous submissions, 200 injected failures and 200 cancellations. Descriptors stayed at 5, threads at 1, children and pending requests at zero, peak RSS 36683776 to 92553216 bytes, temporary storage 16384 to 1699840 bytes. Full matrix, tag and publication remain pending.

Additional verification on main included 30 requests in tests/gguf.py on the native Linux ARM64 worker, 20 done and 10 cancelled after one token in 6.391 seconds. The host switched between two verified quantizations of SmolLM2 over 120 generations in 25.573 seconds. RSS moved from 30,605,312 to 89,686,016 bytes, descriptors stayed at 3, child count stayed at 0 and model storage stayed at 217,558,208 bytes. This exercised file switching within one model family. The 4B pair was not tested on a device.

## Published developer prerelease

The [main matrix](https://github.com/illdynamics/penguru-squad/actions/runs/52704364339) passed at `ffe8a399473e5364c77cb290e41cfd269c00a58e`. An independent local collection of the nine CI artifacts matched the eleven files from the integrity job byte for byte. Created the lightweight v0.2.7 tag at that commit. The [tag workflow](https://github.com/illdynamics/penguru-squad/actions/runs/52706282729) rebuilt the tagged source. The [public prerelease](https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.7) contains eleven custom assets.

Downloaded all eleven through their public URLs without credentials. Compared byte counts and SHA-256 with GitHub, ran tools/release_manifest.py verify and shasum -a 256 -c SHA256SUMS, verified BUILD.txt against the tag and workflow, and compared the public IPA with the tag job upload. Both downloaded DMGs passed hdiutil verification, read-only mounting, architecture, signature, shortcut and license checks. The public IPA passed tools/ipa.py. Its runner used macOS 15.8.3 arm64, Xcode 16.4, Swift 6.1.2 and iphoneos 18.5 targeting iOS 16.0 with a static CPU-only Release build of llama.cpp. No Apple signing identity was available.

| Asset | Bytes | SHA-256 |
|---|---:|---|
| [BUILD.txt](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/BUILD.txt) | 1935 | `f01f1e5c8f87ba3c26db2299b3d45057efb70f6f25359b62e381d83c85c2241a` |
| [SHA256SUMS](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/SHA256SUMS) | 937 | `ef29d618a4c8b28147527b5c2956108259196b334765561da1cbe5aaa40bc013` |
| [penguru-squad-v0.2.7-android-arm64.apk](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-android-arm64.apk) | 5831544 | `8a274037b392368d8f763c2fe17011e20b350c47f02e75f4c3314ac848741f5d` |
| [penguru-squad-v0.2.7-iphone-arm64-unsigned.ipa](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-iphone-arm64-unsigned.ipa) | 2190791 | `38ac6d5781820a302b23665258ca80b98984c692493ee4a47aa927dc89739280` |
| [penguru-squad-v0.2.7-linux-x86_64.deb](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-linux-x86_64.deb) | 2308172 | `6e516e46b19ed18074cde627d521deb41e0a72eb32feddcbcd365484b1dbbe99` |
| [penguru-squad-v0.2.7-linux-x86_64.rpm](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-linux-x86_64.rpm) | 2325350 | `c7391e0ea89d4d4cf139e81ea8f22525d2ab4fd2bba518924e1a08c8a94fec51` |
| [penguru-squad-v0.2.7-mac-intel.dmg](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-mac-intel.dmg) | 12308844 | `570df157daa45a84c885bad0bc13645775d5941d8ddfe6c03cd9e3b602bbd44f` |
| [penguru-squad-v0.2.7-mac-silicon.dmg](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-mac-silicon.dmg) | 11212561 | `bfebcfe1fe08a75e2964098e4e7b394df0b1506c7629e05f502527ba66ae5fcd` |
| [penguru-squad-v0.2.7-nuxel-arm64.rpm](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-nuxel-arm64.rpm) | 8846773 | `6e8f2d39fa56c733d25e2d376a5e8e7e0364819fc47bf5780193861b7b6a33b3` |
| [penguru-squad-v0.2.7-source.zip](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-source.zip) | 14723095 | `6bbd2947b06bc86196f89aaa8d3ac0ea4b07439775359179cdd7e0ab68284433` |
| [penguru-squad-v0.2.7-windows-x86_64.exe](https://github.com/illdynamics/penguru-squad/releases/download/v0.2.7/penguru-squad-v0.2.7-windows-x86_64.exe) | 11147977 | `6763bdab9e94fcc8cf4e4e1d4417a34ee4a0bcffaf84dd20e865c14b7050a93a` |
