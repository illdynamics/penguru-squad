# Verification scope for 0.2.5

The local Linux checks cover portable bundling, shared voice parsing, recovery fidelity, worker protocol, queue, storage, background fixtures and DEB extraction. Hosted verification adds Chromium tests with simulated recognition and synthesis. These checks do not qualify physical microphones, battery usage, signing continuity or live inference on each platform.

Consult the [release runs](https://github.com/illdynamics/penguru-squad/actions) for actual package results. Publication requires all nine artifacts, a matching tag and commit, and checksum validation. The publisher downloads and checks all eleven release assets. [Platform limitations](RELEASE-v0.2.5.md) remain applicable.
