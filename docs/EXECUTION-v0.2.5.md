# 0.2.5 execution

Base dd29c231d83f396a89b7c4da72a7aa02c7f740e7 includes PRs 1 and 3. The 0.2.4 tag already exists. Its first run lost both Apple Silicon and iPhone jobs before a runner started. Keep that tag intact.

The 0.2.5 main release request tags the verified commit and publishes those same payloads. This avoids requiring a second allocation of all Apple runners and a second debug signing identity. The independent tag trigger remains available. Check the release workflow and BUILD.txt for the final commit, run ID and publication status.
