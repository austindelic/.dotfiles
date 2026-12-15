---
name: dotfiles-maintainer
description: Maintain this Mac’s mise-managed dotfiles, including app settings, deployment drift and fresh-machine setup.
---

Work from ~/.dotfiles. Compare git status, mise dot status and the target of any existing symlink before choosing which side holds the edits. Use mise/conf.d/dotfiles.toml for deployments and packages.toml for Homebrew. Check both the global mise/config.toml and the repository .mise.toml when a tool resolves differently outside the checkout.

For apps that replace links on save, use individual copy-mode files. Preview dots backup to import app changes or dots sync to deploy repository changes. Review the diff before applying either direction. Preserve local profiles and credentials. Run mise run test and mise run doctor, and distinguish failures in the temporary home from live drift.
