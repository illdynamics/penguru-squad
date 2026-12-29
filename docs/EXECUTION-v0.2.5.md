# 0.2.5 execution

Base dd29c231d83f396a89b7c4da72a7aa02c7f740e7 includes PRs 1 and 3. The 0.2.4 tag already exists. Its first run lost both Apple Silicon and iPhone jobs before a runner started. Keep that tag intact.

The 0.2.5 main release request tags the verified commit and publishes those same payloads. This avoids requiring a second allocation of all Apple runners and a second debug signing identity. The independent tag trigger remains available. Check the release workflow and BUILD.txt for the final commit, run ID and publication status.

## Publication evidence

- Main release commit: `1d9e2fff737711de8c8cdc43068df63818efb91d`.
- Hosted run: [52619002376](https://github.com/illdynamics/penguru-squad/actions/runs/52619002376) completed successfully after retrying one transient `macos-26` queue cancellation. `verify`, `android`, `linux`, `nuxel`, `windows`, `mac (macos-15-intel, x86_64)`, `mac (macos-26, arm64)`, `integrity`, `tag`, and `release` all passed.
- Tag `v0.2.5` points to that commit; the prerelease has all eleven assets at https://github.com/illdynamics/penguru-squad/releases/tag/v0.2.5. Downloaded `SHA256SUMS` verified all nine payloads.
