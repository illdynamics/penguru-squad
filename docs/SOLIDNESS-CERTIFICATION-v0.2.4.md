# PenGuru Squad 0.2.4 qualification

**Developer build.** This report captures evidence before the publication run. For publication check the tag, release page and the commit and Actions URL in BUILD.txt. A prerelease does not establish production signing or physical-device qualification.

## Reproduction and scope

| Command or gate | Evidence |
|---|---|
| bash tests/check.sh | 11 s, exit 0. 27 unittest methods across four modules, plus separate Python and Node scripts, shell syntax and JavaScript syntax checks |
| bash tests/java.sh | 1 s, exit 0. Java wake routing and endpoint fixtures |
| python3 tests/recovery.py | Exit 0. 28 unchanged historical blobs, including 11 original Java sources |
| python3 tests/workflow.py | Exit 0. Workflow graph, action pins, shell syntax, missing file rejection and tamper detection |
| python3 tests/android.py dist/android/penguru-squad-debug.apk | Exit 0. 14 original assets, two original native libraries, DEX bridge, ARM64 executable and license |
| bash packaging/linux.sh deb | 1 s, exit 0. Metadata, extraction and self-check |
| python3 -W error -m compileall -q services portable tests android/local | Exit 0. The four subsecond commands above rounded to zero seconds on the shell timer |
| python3 tests/browser.py | Hosted verify passed in [run 52585200202](https://github.com/illdynamics/penguru-squad/actions/runs/52585200202) and again in main [run 52593419041](https://github.com/illdynamics/penguru-squad/actions/runs/52593419041). Chromium with simulated launcher and microphone. No local browser binary |
| PENGURU_CYCLES=2500 python3 tests/endurance.py | 92.847 s, exit 0. 32 simultaneous submissions, 2,500 ASK and loopback cycles, 100 controller exceptions and 100 cancellations. Twelve slow clients filled the server slots. Descriptors 5 to 5, threads 1 to 1, queue 0 to 0, peak RSS 29,472 to 32,296 KiB, state 16,384 to 864,256 bytes. Persistent request history grows. Independent R2 Alpine aarch64 VM sustained repeat: `PENGURU_CYCLES=10000` in 33.522 s, 400 injected exceptions and 400 cancellations, descriptors 5 to 5, threads 1 to 1, pending 0, peak RSS 33,068 to 38,184 KiB, state 16,384 to 3,420,160 bytes |
| python3 tests/gguf.py MODEL_DIRECTORY 120 | 52.408 s, exit 0. Linux x86_64 CPU with pinned llama.cpp and the [verified small model](RELEASE-v0.2.4.md#android-models). 80 successful 12-token replies and 40 first-token cancellations. No worker PID retained after each request. Independent R2 Alpine aarch64 VM repeat: `tests/gguf.py model 60` completed in 8.122 s (40 nonempty 12-token replies, 20 first-token cancellations); `tests/gguf.py model 24` completed in 3.161 s |

To repeat inference, check out the llama.cpp commit in [the inventory](DEPENDENCIES-v0.2.4.txt), build its shared llama target for the host, then compile worker.c against those headers and libraries. For an unprivileged isolated test use the compile-time definition `-DPENGURU_LOCK='"worker.lock"'` in a private writable working directory. Set NUXEL_LLAMA_LIB and NUXEL_LLAMA_WORKER to the absolute library and executable paths. Supply a directory containing only the pinned SmolLM2 GGUF. The script verifies its SHA-256. No chat history or model weights are required in Git.

The local Android cross-build used NDK r27c, SDK 35, JDK 21 compiler modules with Java 8 source/target and D8. APK signing was checked with apksigner. Hosted builds use JDK 17. The emulator targets x86_64 and cannot verify ARM64 model execution. Nuxel user audio, power loss, multi-day behavior, thermal effects, the two full-size GGUF models and device upgrades remain open. R2 production-path tests add authoritative terminal/result/exit validation and cancellation cleanup fixtures. `tests/emulator.sh` now records the AVD path emitted by `avdmanager`, exports its parent as `ANDROID_AVD_HOME`, and verifies both the AVD and `emulator -list-avds` before boot. Main [run 52593419041](https://github.com/illdynamics/penguru-squad/actions/runs/52593419041) passed verify, Android API 35 emulator startup, Linux, Nuxel, Windows, both Mac architectures, iPhone, and the independent integrity job.

## Evidence scores

These are estimates of demonstrated scope, not percentages of passing tests. The supplied baseline is an estimate. Overall weights native execution, regression and release evidence more heavily than optional features. Scores include deductions for unverified execution.

| Area | Baseline | Score | Evidence and remaining gap |
|---|---:|---:|---|
| Overall | 90 | 91 | Real CPU inference and packaged Android worker. Device gates open |
| Core | 96 | 96 | Routing and session isolation passed. No device soak |
| Worker protocol | 98 | 98 | Missing, late and duplicate outcomes tested. No exhaustive fuzzing |
| Native inference | 94 | 96 | Real repeated generation and cancellation. Larger models pending |
| Scheduler | 98 | 96 | Revision-aware reuse. Sustained multi-model switching pending |
| Android standalone inference | 35 | 70 | NDK executable, API 35 emulator startup, Java importer and UI tests; x86_64 emulator cannot verify ARM64 model generation. |
| Voice state machine | 97 | 94 | Wake, stop, disconnection and consent fixtures. No acoustic qualification |
| Nuxel background voice | 55 | 68 | User unit and serial capture tests. Launcher and ALSA integration pending |
| Android background voice | 78 | 81 | Foreground service, focus and permission teardown compiled. Screen-off behavior pending |
| Storage | 96 | 96 | Directory sync, serialization and fault injection. No simulated full power loss |
| HTTP security | 95 | 95 | Origin, framing, capacity and slow-client checks. No independent audit |
| Supply chain | 76 | 86 | Action pins, SDK archive hash and direct inventory. No complete transitive audit |
| Rollback | 88 | 88 | Receipt checks and atomic replacement. No device rollback rehearsal |
| Long-running reliability | 78 | 84 | Bounded workload and measured growth. No multi-day evidence |
| Regression | 97 | 98 | Local suite, hosted browser and API 35 emulator startup in main run 52593419041. Real devices pending. |
| Artifact integrity | 99 | 98 | Main run 52593419041 passed the nine-file gate; final tag is still a separate gate. |
| Release automation | 98 | 96 | Main integrity gate passed; tagged dispatch and download comparison await v0.2.4 publication evidence. |
| Documentation | 96 | 97 | Setup, direct inputs, limits and recovery documented. Device procedures need rehearsal |
| Release readiness | 90 | 89 | Suitable for developer evaluation subject to hosted checks. No production credentials |

The [README](../README.md) lists all eight platform capabilities. Linux desktop packages and hosted Windows and Mac self-checks exercise startup. iPhone is an unsigned build only. Nuxel is a native overlay that requires explicit application. No physical target is certified by this report.


## Final publication and local evidence

- The pre-existing `v0.2.4` tag was not moved; tag object `54296c6` points at
  `dd29c23`. Its developer prerelease remains at
  https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.4 with nine
  payloads, `SHA256SUMS` and `BUILD.txt` (eleven assets). All eleven downloaded
  assets passed `sha256sum -c SHA256SUMS`; `BUILD.txt` records run
  `52594280463`.
- The final source checkpoint passed local `tests/workflow.py`, `tests/check.sh`,
  Java tests, both Playwright browser checks, recovery checks, portable model
  checks and the `PENGURU_CYCLES=1200` endurance run (8.532 s, 32 concurrent
  submissions, 48 injected exceptions, 48 cancellations, zero pending requests,
  threads 1 -> 1; descriptor count unavailable on macOS).
- Hosted [`52607609402`](https://github.com/illdynamics/penguru-squad/actions/runs/52607609402)
  passed all seven build jobs plus the independent integrity job, including
  the API 35 emulator startup smoke test and Linux native inference fixture.
  Later documentation and workflow checkpoint runs are recorded by GitHub
  Actions and do not retroactively change the published tag.
- Real local inference: after compiling pinned llama.cpp `de32b268`, the
  portable model test generated twice from the SHA-256 verified SmolLM2
  `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d` GGUF.
  This is x86_64/arm64 host evidence, not a physical Android or Nuxel handset
  claim. Device signing continuity, iOS provisioning, 4B model execution,
  battery/thermal soak and Nuxel acoustic qualification remain open.
