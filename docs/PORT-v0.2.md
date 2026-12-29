# Port review · 29 December 2026

## What the recovery established

GitHub resolves [293fe57e](https://github.com/illdynamics/nuxel/commit/293fe57eff317056eaf0fc3520613480ab56825e) by full SHA. The branch need not be restored to use the snapshot. Its .github tree has the Nuxel release workflow and no standalone Android workflow. The new build replaces the v0.1 repack path. The historical report and [provenance](PROVENANCE.md) document the local tag and 20-commit chain.

All 32 original Android blob IDs are listed in recovered/android-blobs.tsv. The recovered working copy changed the last find invocation of stage-web.sh for portability. The snapshot preserved the original. Against the GitHub tree, v0.2 changes only the Android manifest and the two build scripts inside android/penguru-squad. All 11 Java files are intact. The separate Node voice test uses defineProperty for navigator on current Node.

The reference APK SHA-256 is 65c5e3fa52eb9b44ead38d970936a3910a25a99d7830d11807670f5304453bf7. Its 14 public assets and both packaged Whisper binaries matched the staged input byte for byte. This establishes payload provenance. It does not establish a byte-identical rebuilt DEX, signature or APK.

## Native merge decisions

The native baseline is [8bacd360](https://github.com/illdynamics/nuxel/commit/8bacd360124d946921118618619a486bd81695de), verified as main during this export. The recovered delta report used another main revision. Comparing actual service files showed the older Android service predates the Beak package, separate TTS implementation and stricter boolean checks. The archived report incorrectly described the mint-android-token tool as removed. It exists in the recovery and is retained under docs/recovered for review only. The historical G0 test requires other Nuxel bridge modules and a system permission registry. It is not counted as passed.

| Area | v0.2 behavior |
| --- | --- |
| Voice commands | Recovered wake variants and ChatBird / CodeBird selection. Native Whisper and Qwen outputs discard subtitle markers and non-speech. Hands-free capture requires a wake phrase every turn. |
| Endpointing | Native Web Audio uses an adaptive noise floor, 160 ms speech threshold and user-selected silence window. It consumes PCM rather than Android recognizer callbacks. |
| Playback | Native Piper uses bounded chunks, cancellation and playback-rate control. Re-arming waits for response completion. Android notification speech stays inside its foreground service. |
| Identity | Restored the APK branch's PenGuru system prompt to both native workers. |
| Settings | In-app Beak controls use the same service as Nuxel Settings. The legacy Android installer removed the Settings panel and altered bridge origins. The scoped native installer preserves Settings and launcher authentication. |
| Downloads | The Android catalog has eight packages and three downloadable runtimes. Native core uses four signed packages with matching source revisions, plus Beak staging. Native batches are serial, with a 1 GiB reserve, revision consent and cancellation. Staging alone never qualifies a model. |
| Generation | Android local-engine.js calls replyFor and uses language rules. Downloaded archives alone do not enable neural inference. Native Nuxel retains the worker, signed registry, tests and MiniLM path. |
| Hardware boundaries | No Android permissions, APK runtime archives or Android background service are installed into Linux. Existing Nuxel icons are retained. The screen-off microphone, Android boot behavior and system recognizer are platform-specific. |

## Validation scope

Local checks passed for the Android reference, asset staging, Java voice router and VAD with a simulated clock, both recovered Node tests, the Nuxel service suite including six installer checks, controller ownership, launcher validation, voice filtering, simulated hands-free sessions, sequential downloads, core model revision parity, portable JS routing and the desktop HTTP interface. The worker compiled as an x86_64 object with the headers from the pinned llama.cpp revision. The AMD64 DEB built, extracted and passed a local startup check. The workflow parsed as YAML, its dependency set was checked, and Bash snippets passed syntax checks.

Hosted jobs have not run here. Android SDK compilation, Apple and Windows packaging, RPM creation, ARM64 linking, Chromium, live audio, real inference and phone installation remain unverified. No remote repository, tag, release or device was modified. Generated artifacts are developer builds. The original Pixel APK is the only supplied prebuilt Android binary.
