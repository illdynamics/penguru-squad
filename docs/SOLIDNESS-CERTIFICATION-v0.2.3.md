# v0.2.3 qualification report

**Uncertified candidate.** Baseline 3eceda5, latest direct main checkpoint bd280fc, inference and integrity changes in [PR 1](https://github.com/illdynamics/penguru-squad/pull/1). This snapshot predates the final PR build. No physical target was qualified in this session.

## Evidence

- [883e66b](https://github.com/illdynamics/penguru-squad/actions/runs/52578730544) completed all eight build and verification jobs. The tag-only publisher was skipped as expected. Eight nonempty artifact groups were listed, including both Linux packages in one group. This proves an intermediate build. It does not certify later changes.
- [bd280fc](https://github.com/illdynamics/penguru-squad/actions/runs/52579111126) passed verify, Android, Linux, Windows, iOS and Nuxel at review time. Two Mac jobs were queued. [First PR run](https://github.com/illdynamics/penguru-squad/actions/runs/52579695267) started for 3c2902b.
- Local tests/check.sh exited 0 with 23 unittest cases across four modules, plus standalone assertion scripts and syntax checks. tests/java.sh, tests/workflow.py and packaging/linux.sh deb each exited 0. Chromium was unavailable locally. Hosted verify includes Chromium with simulated device I/O. The checksum fixture used synthetic archives.
- 32 simultaneous requests yielded one acceptance and 31 busy responses. A further 250 clarification requests and loopback bind/close cycles left zero pending requests and five descriptors before and after. Total 5.574 seconds. No memory trend, thermal or long-run conclusion follows.
- Android checks matched 28 unchanged historical blobs, 14 staged assets and both JNI libraries. All 11 recovered Java sources remain unchanged. See [provenance](PROVENANCE.md). The reference APK was preserved.

## BAM-o-meter

Judgment scores reflect demonstrated work only. The baseline and targets are supplied estimates. Overall is the rounded unweighted mean of nine component scores. The improvement is nine points. Scores are not pass percentages.

| Area | Prior | Candidate | Target | Evidence and deduction |
|---|---:|---:|---:|---|
| Overall | 79 | 88 | 95 | Partial release and device evidence |
| Core | 89 | 92 | 97 | Queue isolation, races, restart and protocol fixtures passed. Real workload cancellation outstanding |
| Native Nuxel | 86 | 87 | 95 | ARM RPM and controller passed. No live OS integration |
| Voice | 85 | 87 | 95 | Java VAD, wake, noise, disconnect and rearm fixtures. No acoustic qualification |
| Security | 76 | 82 | 95 | Identity, consent, framing and linked path tests. Dependency and privilege review incomplete |
| Cross-platform | 73 | 85 | 95 | Native hosted builds and desktop startup. Device and install matrix incomplete |
| Release readiness | 64 | 78 | 98 | Intermediate artifacts and checksum fixtures. Final publication unverified |
| Regression | 88 | 92 | 98 | Bounded suites and short concurrency run. Missing real model and device cases |
| Documentation | 92 | 95 | 98 | Build, recovery and capability guides checked against source. Upgrade procedures not rehearsed on devices |
| Android fidelity | 98 | 98 | 98 | Blob, APK and asset comparisons. No installed Pixel comparison |

## Platform and subsystem detail

| Target or subsystem | /100 | Demonstrated scope and remaining gate |
|---|---:|---|
| Android | 84 | Debug APK build and metadata, Java fixtures. Signing continuity and foreground service behavior untested |
| Nuxel ARM64 | 87 | Native RPM and runtime linkage. No installed-device startup or rollback |
| Debian/Ubuntu AMD64 | 90 | Local DEB metadata, extraction and self-check. No installed upgrade cycle |
| Fedora AMD64 | 85 | Hosted RPM query and extracted check. No Fedora transaction |
| Windows x64 | 84 | PE architecture and launcher self-check. No interactive or signed distribution test |
| macOS Intel | 84 | Native bundle startup. No Gatekeeper distribution test |
| macOS ARM64 | 84 | Native bundle startup. No notarization or physical Mac test |
| iOS ARM64 | 68 | SDK build, plist, architecture and IPA. No provisioning or launch |
| Source archive | 90 | Hosted git archive. Final public checksum pending |
| ChatBird / CodeBird | 76 each | Routing and model metadata verified. No actual generation here |
| SonarBird | 78 | Rule and confidence tests. Real classifier weights unavailable |
| Beak | 82 | Consent and speech control fixtures. Real ASR and playback unavailable |
| Controller / scheduler | 92 | Ownership, crash recovery and admission checks. No long hardware run |
| Worker / llama.cpp | 80 | Compiled earlier ARM worker and subprocess fixtures. No verified GGUF output |
| Model store | 84 | Corruption, storage, signature and cancellation tests. Full network interruption and removal races pending |
| Bridge and desktop HTTP | 86 | Session, verb and framing fixtures. No independent audit |
| Installer / rollback | 81 | Merge and interrupted replacement tests. No root-level upgrade rehearsal |
| Diagnostics | 80 | Bounded history, worker status and redaction checks by inspection. No long-term resource profile |

Release gates still include an integrated final main run, verification of all nine payloads and checksums, model and physical validation, and inspection of a tag-created prerelease. No tag should be placed on this evidence alone.
