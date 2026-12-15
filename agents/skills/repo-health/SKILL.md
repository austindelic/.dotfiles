---
name: repo-health
description: Audit an existing repository for maintenance risks, stale configuration, and fresh-clone failures when asked for a health review.
---

Establish the branch, working tree and documented setup first. Compare tracked inputs with what the running environment relies on. Look for generated state, forgotten local dependencies, conflicting manifests and checks that pass without testing the advertised outcome.

Reproduce the highest-impact finding in a disposable directory when possible. For LFS, verify actual content is present. Rank findings by user-visible impact and give a path, evidence, smallest fix and verification for each. Keep proposed removals distinct from verified dead files.
