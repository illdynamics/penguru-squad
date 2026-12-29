# 0.2.6 qualification scope

Evidence is split into source, hosted packaging and physical-device qualification.

- Source checks cover portable rules and policy, worker protocol, queue/cancellation, storage durability, model catalog parity, atomic model replacement, voice state machines, Android blob provenance, workflow syntax and release inventory.
- Hosted platform jobs build each payload natively, validate architecture/package metadata, run self-checks or startup checks where the runner permits, and retain independent artifacts.
- Release Integrity rejects missing, unexpected, duplicate, empty or wrong-version files; checks APK/IPA/ZIP structure, DEB and RPM metadata, PE/DMG format signatures, checksums and source metadata.
- Publish Release rechecks hashes and `BUILD.txt`, verifies the tag commit, creates the prerelease and downloads every published asset. Verify Published Release repeats the exact eleven-asset check.

Physical-device qualification remains separate. The iPhone IPA is unsigned; macOS DMGs are ad hoc signed; Android and Windows use developer signing. No claim is made for physical ARM64 device inference, battery/thermal endurance, microphone hardware, or production installer signing.
