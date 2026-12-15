---
name: dependency-upgrade
description: Plan and execute dependency or toolchain upgrades with compatibility checks and a reproducible rollback.
---

Identify the owning manager, effective executable and version constraint before updating. In mise, distinguish scoped locks from global tools and range-preserving upgrades from explicit pin changes. Check upstream migration notes for the versions crossed.

Record a baseline, upgrade compatible groups independently and review lockfile churn and generated code. Run the consumer’s smallest meaningful test with the new version. Retain previous versions until verified. Report the rollback command or prior pin, plus any migration that cannot be reversed by restoring the lockfile.
