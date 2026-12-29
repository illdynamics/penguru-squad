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
