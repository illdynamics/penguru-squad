# Verification scope for 0.2.7

Tests cover revision-specific boolean consent, interrupted transfers, cancellation, private staging, checksum mismatches, HTTP origin checks and preserving previous verified weights.

## Release pipeline

- `tests/workflow.py` exercises the real `tools/release_manifest.py` collect → verify path, including CI-artifact → versioned-filename normalization, checksum generation, `BUILD.txt` provenance and rejection of a missing iPhone payload.
- `tools/ipa.py` certifies the IPA with `lipo`, `vtool`, `plutil`, `otool`, `nm` and `codesign`: single ARM64 slice, `platform IOS`, `minos 16.0`, iPhoneOS bundle metadata, usage descriptions, executable permissions, safe archive paths and presence of the statically linked native engine.
- Both Mac DMGs are verified, mounted read-only and inspected for `PenGuru.app`, the `Applications` shortcut, the llama.cpp license, architecture, signature and self-check.
- The release publisher consumes only the independently verified eleven-asset set and refuses to mutate an existing release with a conflicting inventory.

## Limits

Only a passing CI run establishes per-platform results. Hardware validation of battery drain, acoustic behavior, memory pressure with 4B models, iOS provisioning and physical-device installation/inference still requires representative devices, including an iPhone X for the iOS 16 path. These developer builds are not certified production packages.
