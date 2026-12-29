# PenGuru Squad v0.2.4 developer release

See the [platform table and build instructions](../README.md), [qualification](SOLIDNESS-CERTIFICATION-v0.2.4.md), [Android provenance](PROVENANCE.md) and [direct dependencies](DEPENDENCIES-v0.2.4.txt). This build is intended for evaluation. The unsigned IPA requires provisioning and signing. The APK uses a CI debug key. macOS bundles are ad hoc signed and Windows is portable.

## Android models

The ARM64 APK includes a native llama.cpp executable. No weights are bundled. Review each model license, obtain the exact GGUF and import through Android's document picker. The worker runs from the installed native library directory, never from downloaded archives. Imports stream into private staging, verify size and SHA-256, then atomically replace only the matching model. Existing downloads in shared storage are left alone. Switching engines affects subsequent requests. Stop the active request first.

| Engine | Revision and file | SHA-256 |
|---|---|---|
| SmolLM2 for both roles | [135M Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/09816acd5d99df7be770d85ea30822623dab342c) | `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d` |
| ChatBird | [4B manifest](../services/nuxel-penguru/manifests/chatbird-gguf-q4km.json) | `8827d0e2850e47cb78fe13bdb583618be9c07dab1f20149c0918e5c399a3733c` |
| CodeBird | [4B manifest](../services/nuxel-penguru/manifests/codebird-gguf-q4km.json) | `dec96e8cf2e11b613bb46513dec485377f9ca5a351e71712ee0e244f287c6790` |

The phone checks available RAM and uses a 1,024 or 2,048 token context with at most 256 generated tokens. Model compatibility and peak memory still depend on the handset. The chat view polls token progress. A missing worker, invalid model or insufficient RAM returns an error. Select built-in rules explicitly for non-neural handling. Android background voice uses the recovered notification service and rules. The foreground GGUF integration does not turn the background service into an LLM. Android speech providers may use the network.

## Verification and trust

Download the nine payloads with SHA256SUMS and BUILD.txt from the same GitHub release. Run `sha256sum -c SHA256SUMS` in that directory. Compare the source commit, version and Actions URL in BUILD.txt with the tag and release run. Checksums detect corruption. They are not publisher signatures. The component inventory covers direct dependencies, not every transitive library. CI signs the debug APK temporarily. Keep existing signing credentials outside source control.

Nuxel uses separate control and download services. The launcher binds app identity to a session. The user microphone service uses a separate short-lived launcher credential and never requests root. Model output is text only. No shell is invoked from generated content. Directory locks coordinate installs and deletion. File and directory synchronization improve durability but sudden power loss has not been tested.

## Upgrade and rollback

Back up user settings and conversations privately. Retain the prior installers and their hashes. Keep the recovered Android installation. In-place updates require the original signing identity and an accepted version code. Use a fresh test profile or emulator for differently signed debug APKs. Do not remove the reference app. Private imports are app data and disappear on uninstall.

On Linux use the native package manager to upgrade, reinstall the prior package or remove it. On Windows and macOS close the app and replace the portable bundle. Retain external models. For iOS use the matching signed identity and provisioning profile. On Nuxel stop both services and the user listener before applying the RPM. Preserve the activation receipt. Use rollback-device.py with that receipt before removing the RPM. The rollback checks for later edits. Reconcile any changes before continuing. Full device upgrade and rollback remain unqualified.


## Publication checkpoint

The developer prerelease is at
https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.4. Download the
nine payloads with `SHA256SUMS` and `BUILD.txt` from that release, verify with
`sha256sum -c SHA256SUMS`, and compare `BUILD.txt` with tag object
`54296c6` / commit `dd29c23`. The tag was preserved rather than retargeted.
