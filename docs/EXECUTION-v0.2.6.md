# 0.2.6 execution

Baseline: `c7f097d24961a81c0fcd3d8cca1e49b3086b2a47` (v0.2.5). Historical v0.2.6/v0.2.7 documents were treated as implementation notes; the tag and publication for v0.2.6 were absent.

## Reconciliation

- Preserved the existing portable native llama.cpp runtime, desktop and iPhone GGUF import workflow, model validation, atomic staging, and release integrity architecture.
- Rebuilt the release workflow around the requested nine-payload, eleven-asset surface.
- Split Linux x86_64 packaging into independent `linux_deb` and `linux_rpm` jobs and artifact names.
- Renamed the Nuxel artifact and public RPM to the requested ARM64 convention while retaining aarch64 metadata.
- Replaced Windows ZIP and macOS ZIP publication with directly usable EXE and DMG outputs.
- Promoted the existing Apple SDK iPhone build to a visible, separately named release artifact.
- Updated Android version metadata to `0.2.6` / monotonic version code `10206` and synchronized `VERSION` and `package.json`.
- Added exact inventory, architecture, package-format, checksum, source-commit, tag, and post-publication verification gates.

## Checkpoints

1. `802a56e` — v0.2.6 version metadata and cross-platform workflow reconstruction; local `tests/check.sh` and `tests/workflow.py` passed.
2. `625fffb` — source archive naming aligned with the requested `source.zip` payload.

## Hosted verification

See the Actions run recorded below; all platform jobs must pass before the release tag and publisher are allowed to run.
