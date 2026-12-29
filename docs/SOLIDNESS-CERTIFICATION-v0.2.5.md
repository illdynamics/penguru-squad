# Verification scope for 0.2.5

The local Linux checks cover portable bundling, shared voice parsing, recovery fidelity, worker protocol, queue, storage, background fixtures and DEB extraction. Hosted verification adds Chromium tests with simulated recognition and synthesis. These checks do not qualify physical microphones, battery usage, signing continuity or live inference on each platform.

Consult the [release runs](https://github.com/illdynamics/penguru-squad/actions) for actual package results. Publication requires all nine artifacts, a matching tag and commit, and checksum validation. The publisher downloads and checks all eleven release assets. [Platform limitations](RELEASE-v0.2.5.md) remain applicable.

## Publication evidence

Hosted run [52619002376](https://github.com/illdynamics/penguru-squad/actions/runs/52619002376) passed all platform builds, the nine-file integrity gate, tag creation, and release publication. The published `v0.2.5` prerelease contains eleven assets; downloaded `SHA256SUMS` passed for all nine payloads. This is developer-packaging evidence, not physical-device or signing-continuity qualification.
