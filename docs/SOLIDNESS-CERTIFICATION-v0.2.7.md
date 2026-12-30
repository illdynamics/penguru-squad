# Verification scope for 0.2.7

Tests cover revision-specific boolean consent, interrupted transfers, cancellation, private staging, checksum mismatches, HTTP origin checks and preserving previous verified weights.

## Release pipeline

- `tests/workflow.py` exercises the real `tools/release_manifest.py` collect → verify path, including CI-artifact → versioned-filename normalization, checksum generation, `BUILD.txt` provenance and rejection of a missing iPhone payload.
- `tools/ipa.py` certifies the IPA with `lipo`, `vtool`, `plutil`, `otool`, `nm` and `codesign`: single ARM64 slice, `platform IOS`, `minos 16.0`, iPhoneOS bundle metadata, usage descriptions, executable permissions, safe archive paths and presence of the statically linked native engine.
- Both Mac DMGs are verified, mounted read-only and inspected for `PenGuru.app`, the `Applications` shortcut, the llama.cpp license, architecture, signature and self-check.
- The release publisher consumes only the independently verified eleven-asset set and refuses to mutate an existing release with a conflicting inventory.

## Limits

Only a passing CI run establishes per-platform results. Hardware validation of battery drain, acoustic behavior, memory pressure with 4B models, iOS provisioning and physical-device installation/inference still requires representative devices, including an iPhone X for the iOS 16 path. These developer builds are not certified production packages.

## Local evidence

On Apple Silicon, Xcode 26.2 produced an iOS 16 device executable that passed native unsigned IPA inspection. The host CPU runtime passed 24 real SmolLM2 streaming, cancellation and invalid-file cycles plus final recovery. The controller completed 5,000 synthetic requests with 200 injected exceptions and 200 cancellations. See the [execution ledger](EXECUTION-v0.2.7.md) for measurements and release evidence.

## Release evidence

[All 13 tag jobs passed](https://github.com/illdynamics/penguru-squad/actions/runs/52706282729). All 11 anonymous downloads matched the verified tag artifact byte for byte. All 9 payloads matched SHA256SUMS. The [ledger](EXECUTION-v0.2.7.md#published-developer-prerelease) records file sizes and digests. Both DMGs were mounted again after download. The unsigned IPA passed device ARM64 Mach-O and resource inspection. The published binary targets iOS 16 with the iOS 18.5 SDK, so the optional Apple model path is excluded. No simulator runtime or signing identity was available locally. Installation, audio lifecycle, memory pressure and inference on iPhone X remain unqualified.
