---
name: skill-maintainer
description: Install, remove, reconcile or troubleshoot shared agent skills and their discovery in Codex and Claude.
---

Compare the actual SKILL.md directories, installer records and host-side links. A registry entry alone does not establish discovery. Review upstream scripts and references before installing. Keep installer metadata separate from hand-authored skills.

In ~/.dotfiles link each public skill directory to both hosts in mise/conf.d/dotfiles.toml. Keep private declarations in the ignored agents.local.toml and leave plugin-owned trees with their manager. Check the real entrypoint is a regular file and the description distinguishes its trigger. Run dots skills and the isolated deployment test. Use dots skills --verify for CLI discovery when both clients are available.
