# Verification scope for 0.2.7

Tests cover revision-specific boolean consent, interrupted transfers, cancellation, private staging, checksum mismatches, HTTP origin checks and preserving previous verified weights. The Linux workflow additionally requires generation from a hash-verified SmolLM2 fixture twice. Only a passing run establishes that result. The iPhone SDK build shares the Apple Silicon runner, and its own IPA must pass the release checks.

Hardware validation of battery drain, acoustic behavior, memory pressure with 4B models, iOS provisioning and upgrades still requires representative devices. These developer builds are not certified production packages.
