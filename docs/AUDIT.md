# PenGuru Squad 0.2.5 audit

[Current qualification results](SOLIDNESS-CERTIFICATION-v0.2.5.md) · [Release and upgrade guide](RELEASE-v0.2.5.md) · [Execution ledger](EXECUTION-v0.2.5.md)

This release advances the portable desktop and iPhone clients with shared routing identity, foreground speech, wake-gated hands-free turns, speech controls, local read-aloud and transcript export. It also keeps the nine-payload release workflow tied to the exact verified source commit. Physical microphones, battery/thermal behavior, signing continuity and live inference on every platform remain unqualified by this report.

The v0.2.5 publication is complete: hosted run `52619002376` passed every platform, integrity, tag, and release job, and the `v0.2.5` prerelease exposes all eleven assets. See the [execution ledger](EXECUTION-v0.2.5.md#publication-evidence).

## Historical audit

# PenGuru Squad 0.2.4 audit

[Current qualification results](SOLIDNESS-CERTIFICATION-v0.2.4.md) · [Release and upgrade guide](RELEASE-v0.2.4.md) · [Execution ledger](EXECUTION-v0.2.4.md)

The native worker produced real tokens from a hash-verified model on Linux x86_64. The Android worker was cross-compiled for ARM64 and packaged into a debug APK. Physical-device and sustained battery tests remain open. The older review below records an earlier scope and scoring method.

## Historical 0.2.2 candidate review

These are engineering judgments about the evidence available, not percentages of passing tests. Recovery fidelity scores 96/100. Cross-platform release readiness scores 58/100. The first measures preservation of the historical app. The second weighs reproducible builds, installation, signing, inference and device evidence. A workflow alone earns partial credit.

| Component | /100 | Evidence and remaining gap |
|---|---:|---|
| Pixel APK preservation | 100 | Both supplied copies have SHA-256 65c5e3fa52eb9b44ead38d970936a3910a25a99d7830d11807670f5304453bf7. The installed phone was not queried. |
| Source provenance | 96 | GitHub 293fe57eff317056eaf0fc3520613480ab56825e matched all 11 Java blob IDs and the historical manifest ID. 28 of 32 Android files match the inventory locally. README, manifest and both build scripts differ. This corrects the older three-file claim. |
| Android web and JNI | 98 | All 14 staged assets and both ABI payloads match the APK. No native rebuild. |
| Android voice | 84 | Java router and adaptive endpoint plus Node tests passed. Background microphone and battery behavior need hardware. |
| APK build and upgrades | 62 | SDK script and CI verification present. No new DEX or signing continuity proof. |
| Android local generation | 35 | Built-in rules and optional bridge. Downloads do not prove local LLM execution. |
| Native service and bridge | 85 | Service, routing, worker protocol, controller and bridge checks passed. GitHub main bridge blob a196a07c5ed32d469536747f5844228e4ac63294 matches upstream inventory. Full OS G0 remains separate. |
| Native UI and voice port | 78 | Wake, cancellation, ASR and consent logic tested. Chromium launcher test and real audio pending. |
| Model catalog and downloads | 81 | Revision parity and serial download tests passed. Eight Android models and three runtime entries differ from the native core set. No full model qualification. |
| Nuxel installation | 76 | Six installer tests passed. Existing trust key, OS bridge and Python environment required. Device rollback unproven. |
| Nuxel ARM64 RPM | 52 | Separate native build, ELF and payload checks defined. No live build or inference. |
| Portable desktop | 73 | HTTP boundary and routing checks passed. Real llama-server responses untested. |
| Linux AMD64 DEB | 88 | Built, metadata checked, extracted launcher passed --check. No system install. |
| Linux x86_64 RPM | 55 | Same client, extraction test added. No rpmbuild here. |
| Windows x86_64 | 50 | PyInstaller, PE architecture and startup checks defined. No Windows run. |
| macOS Intel | 49 | Separate app job and architecture check. No build or notarization proof. |
| macOS Apple Silicon | 49 | Same limits on ARM64. |
| iOS ARM64 | 38 | Swift WebKit client, optional Foundation Models, unsigned IPA pipeline. No Xcode or provisioned device test. |
| CI and release | 72 | YAML, dependency graph and Bash syntax checked. Nine named artifacts required. No hosted execution or PowerShell verification. |
| Security and distribution | 59 | Loopback and identity checks passed. Debug signing, dependency review, trust and real permission checks remain. |
| Repository and documentation | 89 | Clean Git export tested. Version checks added. Historical docs retained separately. |

Reproduce from the root with the README commands. The clean archive passed tests/check.sh, tests/java.sh, tests/workflow.py and packaging/linux.sh deb. Chromium could not launch because only the wrapper was installed. Android build stopped at SDK detection. No hosted runs, tags, phone writes or releases were performed. The source archive includes the historical APK and excludes generated dist files. The v0.2 port report describes earlier work.

## v0.2.2 release-workflow update

- Version metadata is centralized in `VERSION` (`0.2.2`), with Android version code `10202`; package, iOS, Linux, source-archive and workflow names all derive from it.
- The release workflow builds source, Android debug APK, Linux DEB/RPM, Nuxel ARM64 RPM, Windows x86_64 ZIP, macOS x86_64/arm64 ZIPs and unsigned iPhone IPA; the tag job checks all nine artifacts and their checksums before creating a GitHub prerelease.
- Local verification: `tests/check.sh`, `tests/java.sh`, `tests/workflow.py`, `tests/recovery.py` and the existing unit checks pass in this checkout. Hosted CI and device/installer gates still require GitHub and physical hardware evidence; this audit does not claim those gates are complete.
