# PenGuru Squad 0.2.3 candidate release notes

No publication or signing continuity is implied. See the [build and installation guide](../README.md), [Android provenance](PROVENANCE.md) and [qualification report](SOLIDNESS-CERTIFICATION-v0.2.3.md).

## Changes since 0.2.2

- Linux and iOS read VERSION. Android uses 10203. Both Mac architectures must run their own startup check. The read-only integrity job collects nine packages and records SHA-256 values before a tag-only publisher can proceed. BUILD.txt identifies the source commit and run. Neither file is a cryptographic signature.
- Queue and thread failures release the generation slot. Restart marks interrupted requests as errors. Clearing a session preserves other sessions' cached replies. Cancellation is scoped to the owner and request.
- Model downloads require explicit boolean consent for the exact revision. New staging directories are private. Hash, size, format and signature checks precede activation. The runtime requires compatible load evidence and generated output for a passing self-test.
- Desktop connections have a 12-client bound and 10-second client socket inactivity timeout. The fixed loopback inference ports use a separate 150-second socket timeout. Ambiguous HTTP framing is rejected.
- The Nuxel microphone follows idle, opening, listening and recognizing states. A disconnect disarms the session. Reconnect and explicitly restart. Device permission, foreground visibility and Beak consent still apply.

## Data flow and trust

The native launcher bridge identifies the app and session. The controller admits one generation and stores request metadata in SQLite. Rules route clear requests. SonarBird may classify when a verified model is ready. Ambiguous requests need clarification. Only allowlisted read actions use the system path. ChatBird and CodeBird use separate GGUF packages in a native worker. Text output grants no tool permissions. The download service runs separately. Nuxel needs no Android userspace.

Beak coordinates speech settings. Each hands-free turn needs a wake phrase. The UI closes capture for transcription and waits for completed playback before rearming. Background microphone use on Nuxel is unsupported. Whisper and Piper need provisioned resources. On Android the recovered code handles local rules, optional bridges and native speech. Downloading runtime files does not establish an integrated Android GGUF generation path. That still needs a compatible runtime binding, validated model loader and device tests.

## Upgrade, rollback and troubleshooting

Back up user data before changes. Keep the prior installer and check its source and checksum. On desktop, close the launcher and replace the portable bundle or use the package manager to upgrade, downgrade or remove the package. Preserve models and browser data separately. macOS uses ad hoc signing without notarization. Windows is portable. For iOS, provision and sign the unsigned IPA with the correct application identity before device tests.

On Nuxel stop both services before applying the RPM as described in the README. Preserve the receipt under /var/backups/nuxel-penguru. To revert, run the matching rollback-device.py as root with that receipt before removing the RPM. It refuses changed targets. Preserve post-install edits and reconcile them manually. Do not remove state, trust roots or models. Review systemctl status for nuxel-penguru, nuxel-penguru-download and nuxel-http-bridge. A busy response means the previous request must finish or be cancelled. A storage error requires the full download plus the 1 GiB reserve. A failed runtime test requires checking architecture, worker permissions, memory and model revision. Only verified packages qualify. A retry may resume a transfer within the same job. There is no guaranteed cross-restart resume.

Keep the reference APK and installed Android app intact. Use the same signing identity and a higher version code for an in-place update. Test a fresh CI debug APK on a separate device or emulator. Never uninstall the original to bypass signature checks. A data-preserving downgrade is not established.
