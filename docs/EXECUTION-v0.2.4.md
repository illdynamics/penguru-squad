# v0.2.4 execution ledger

PR 1 integrated bd280fc and 4aea9d5 (including 3c2902b) in ecd962c.
The merge tree matched the PR exactly. Local check.sh, java.sh and workflow.py
exited 0. PR run 52579967585 had a cancelled ARM Mac job and was retried.
Main run 52583402205 began on the merge. The subsequent branding checkpoint
pins six actions and allows a version-specific main push to tag only after
all nine files pass integrity. The separate tag workflow rechecks all files.
Next validate real inference and harden ordinary generation.

The optional v0.2.3 publication was blocked by automatic review. Its files
remain historical. Only the exact v0.2.4 publication message on main can
initiate the new tag job, and only after the integrity gate passes.

318e5b8 added the original logo, badges, v0.2.4 metadata and CI pins.
Run 52583832075 queued the same Apple Silicon pool as 52583402205.
Use macos-latest with mandatory arm64 uname and Mach-O checks.
Compiled llama.cpp de32b268 on Linux x86_64. The SHA-256 verified 135M
SmolLM2 Q4_K_M fixture completed 80 requests and 40 first-token cancellations
in 52.408 seconds (tests/gguf.py, exit 0). No weights committed.
Nine protocol tests and seven storage tests passed. Next integrate Android.

ce95410 (run 52584385225) hardened production generation and storage.
The longer host workload ran 2,500 ASK and server cycles, 100 injected
controller exceptions and 100 cancellations in 92.847 seconds, exit 0.
Descriptors stayed at 5, threads at 1 and pending requests at zero.
Peak RSS rose from 29,472 to 32,296 KiB. State grew from 16,384 to
864,256 bytes. Slow-client disconnect noise was subsequently handled.

Android NDK r27c produced a 4,981,664-byte arm64-v8a executable. Local
SDK 35 compilation, D8, debug signing and APK payload tests passed.
UI routing uses a native import picker and a separate verified GGUF worker.
The local host has no KVM. CI requests a fresh x86_64 emulator for startup.
Next verify hosted results and Nuxel background listening.

52b6c25 added Android integration and the emulator job in run 52585200202.
The following checkpoint adds a manual, launcher-authorized user listener,
a model directory lock, pinned build dependencies, inventory and release
download verification. Local regression passed 27 unittest cases plus scripts
in 11 seconds. Java and DEB checks took 1 second each. Recovery, workflow,
compiled APK verification and Python warning checks each took under a second
at shell timer resolution. All seven commands exited 0. The host cannot start
a user systemd session. Next inspect hosted Android and complete release docs.

0419ca9 added the listener and integrity changes in run 52585723887.
The final release request uses the exact message documented in the README.
Gate order is main builds, integrity, immutable tag, tagged dispatch, rebuild,
integrity, prerelease and download comparison. BUILD.txt records the exact
published commit and run. A queued job is never counted as a pass.

## R2 feature branch work

- 2026-12-29: PR #1 was verified as already merged at `ecd962c`; its changes are
  present in current main. Current main at mission start was `81abc58`
  (PR #2 logo merge).
- Created `feature/v0.2.4-r2` from `81abc58`; pushed incremental checkpoints.
- `b1d31cf` switched README to `./penguru-squad-logo.png` and stabilized the
  Android AVD setup.
- `ee47b14`, `3ab9ada`, `6b0a4e7`, `c3bc778`, and `69333ed` hardened ordinary
  production inference: required `result`/`op` and generation count markers,
  classified timeout/protocol/cancel/abnormal-EOF endings, rejected nonzero
  worker exits after `done` (generation and load-validation paths), and added
  regression coverage for cancellation races and late process status.
- Local regression after these changes: Python unit modules (`test_storage`,
  `test_worker_protocol` with 14 cases, downloader, registry, routing, beak),
  `tests/controller.py`, `tests/parity.py`, Node UI/downloads/voice/portable
  checks and `tests/check.sh --bounded` all exited 0. `tests/workflow.py` was
  blocked on macOS by Bash 3 lacking `mapfile`; the workflow release script remains
  covered by Linux CI.
- Real inference evidence (independent Alpine aarch64 VM): pinned llama.cpp
  `de32b268`, compiled worker, verified SmolLM2 135M Q4_K_M SHA-256
  `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`.
  `tests/gguf.py model 60` completed 60 requests (40 nonempty 12-token replies,
  20 first-token cancellations) in 8.122 s with no retained worker PID; a
  24-request repeat completed in 3.161 s. This VM test is host-Linux inference,
  not an Android phone/emulator qualification.
- Sustained host endurance: `PENGURU_CYCLES=10000` on Alpine aarch64 VM
  completed 10,000 ASK/server cycles with 32 concurrent submissions, 400 injected
  exceptions, 400 cancellations in 33.522 s; descriptors 5 -> 5, threads 1 -> 1,
  pending 0, peak RSS 33,068 -> 38,184 KiB, state grew 16,384 -> 3,420,160 bytes.
- Android emulator job investigations: the API 35 x86_64 image boots on hosted
  runners only when its AVD is created in the authoritative `ANDROID_USER_HOME`.
  `tests/emulator.sh` now discovers the `.ini` path emitted by `avdmanager`, exports
  its parent as `ANDROID_AVD_HOME`, and verifies `emulator -list-avds` before
  boot. Hosted Android/model-device execution remains an external gate; the local
  ARM64 VM cannot run x86 Android system images without KVM/emulation.

Next executable actions: merge `feature/v0.2.4-r2` into main, wait for a clean
main matrix and independent integrity job, then create `v0.2.4` and publish the
nine-payload prerelease through the existing tag-only workflow. Do not claim
Android physical-device inference, Nuxel physical audio/battery, or iOS
provisioning from these host evidence points.


## Final v0.2.4 integration checkpoint

- PR #1 (`verify-v0.2.3-integrity`) was already merged on the hosted
  repository at `ecd962c`; its nine-artifact integrity gate, inference checks,
  endurance tooling and historical v0.2.3 reports are present in the current
  tree. PR #2 supplied the PNG logo; PR #3 supplied the R2 Android and
  inference work.
- `67687f2` restored `VERSION`, package metadata and Android `versionCode`
  10204/`versionName` 0.2.4, made the tag guard and release dependency inventory
  version-derived, removed the release script's Bash 4-only `mapfile` use,
  and added a source-audit step. Workflow fixture: exit 0.
- `7a34588`, `cb927da`, `a9251fc` hardened durable model staging, rejected
  duplicate/late worker events and late nonzero statuses, preserved private
  record-directory semantics, and added a private Nuxel background-session
  marker with cleanup. `tests/test_worker_protocol.py`: 15 tests PASS.
- `a814e96` synchronized the README/changelog at v0.2.4; `07986ab` and
  `457af80` made release repair idempotent while preserving an already
  published tag/release and extended the workflow fixture accordingly.
- Hosted run [52607609402](https://github.com/illdynamics/penguru-squad/actions/runs/52607609402)
  (commit `67687f2`) passed verify, Android API 35 emulator smoke test, Linux
  native portable inference, Nuxel ARM64 runtime, Windows, macOS Intel,
  macOS Apple Silicon and the independent nine-file integrity job. Later
  commits retain the same workflow contract; later checkpoint commits were pushed with hosted runs recorded in GitHub Actions, while the final tree also passed the local workflow fixture.
- Local browser checks passed with Playwright Chromium (`tests/browser.py`,
  `tests/portable_browser.py`). Local endurance `PENGURU_CYCLES=1200` passed
  in 8.532 s with 32 concurrent submissions, 48 injected exceptions, 48
  cancellations, zero pending requests and stable thread count. macOS has no
  `/proc/self/fd`, so descriptor count is not claimed locally.
- After building the pinned host shared library, `tests/portable_inference.py`
  completed two real SmolLM2 generations from the hash-verified
  `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d` fixture.
  The larger 4B model download was not retained; Android physical ARM64 and
  Nuxel handset runtime remain hardware gates.
- Existing tag `v0.2.4` and prerelease were preserved (no silent retarget):
  tag object `54296c6`, commit `dd29c23`, release
  https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.4. All eleven
  release assets downloaded and `sha256sum -c SHA256SUMS` passed; `BUILD.txt`
  records commit `dd29c23` and run `52594280463`. The release is a developer
  prerelease; physical device, signing-continuity and production qualification
  remain explicit limitations.
