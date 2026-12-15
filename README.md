# Dotfiles

[mise](https://mise.jdx.dev) links the config files, installs the Homebrew
packages and installs the dev tools.

| File                        | What it holds                             |
| --------------------------- | ----------------------------------------- |
| `mise/conf.d/dotfiles.toml` | Which files are linked where              |
| `mise/conf.d/packages.toml` | Homebrew formulae, apps and fonts (macOS) |
| `mise/config.toml`          | Dev tools, environment and settings       |

## New Mac

Install Homebrew, then mise, Git LFS and the GitHub CLI. Sign in to GitHub, because one of
the dev tools comes from a private repo:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
/opt/homebrew/bin/brew install mise gh git-lfs
/opt/homebrew/bin/git-lfs install
/opt/homebrew/bin/gh auth login
```

Clone the repo and add your API keys to `mise/.env`, which is not in git:

```bash
git clone https://github.com/austindelic/.dotfiles.git ~/.dotfiles
git -C ~/.dotfiles lfs pull
cp ~/.dotfiles/mise/.env.example ~/.dotfiles/mise/.env
```

In `mise/conf.d/dotfiles.toml`, change the Zen profile folder to the one on this
Mac. Then preview and run the setup:

```bash
export PATH="/opt/homebrew/bin:$PATH"
export MISE_CONFIG_DIR=~/.dotfiles/mise
mise bootstrap --dry-run
mise bootstrap
unset MISE_CONFIG_DIR
exec zsh -l
```

`MISE_CONFIG_DIR` is only needed the first time, before the links exist.

## Managing this Mac

Run `dots` in Zsh from any directory to list the tasks. In an existing shell,
load the function once with `source ~/.dotfiles/zsh/config/.zshrc.d/dots.zsh`.
Outside Zsh, use `mise -C ~/.dotfiles run doctor` or another task name.

| Command | What it does |
| --- | --- |
| `dots doctor` | Check bootstrap state, Git LFS files and Zsh syntax. Warn about untracked agent files. |
| `dots status` | Show Git changes and deployed file drift. |
| `dots sync` | Preview deploying repo files to this Mac. |
| `dots backup` | Preview copying app edits back to the repo. |
| `dots update` | Preview upgrades to mise tools and declared, installed packages. |
| `dots clean` | Preview pruning unused mise versions and Homebrew cleanup. |
| `dots audit` | List unlisted formulae, multiple executable paths and stale skill entries. |
| `dots skills` | Check both sets of links. Add `--verify` to query Codex and Claude directly. |
| `dots test` | Test file deployment and edit capture in a temporary home without installing tools. |
| `dots bench` | Benchmark Zsh startup with hyperfine. |
| `dots edit` | Open the repo in Zed. |

Review the preview before adding `--apply` to `sync`, `backup`, `update` or
`clean`. Cleanup can remove versions needed by projects mise hasn't seen.
Package pruning stays manual. Run `dots update --help` for task options.

## Shared agent setup

Edit `agents/AGENTS.md` once for both apps. Codex links it directly and Claude
imports it through `agents/CLAUDE.md`, alongside the existing home rules.

Keep public skills in `agents/skills/<name>/`. Add one directory link per
provider in `mise/conf.d/dotfiles.toml`, following the find-docs entries.
Linking individual SKILL.md files prevents Codex from discovering them.
Keep plugin-managed skills and app credentials outside this setup.

For private skills use `agents/private/skills/<name>/` and declare the same
pair of links under `[dotfiles]` in `mise/conf.d/agents.local.toml`. Both
locations are ignored. Restore them separately from a private backup on a
new Mac, including any personal home rules. Never commit them here.

Run `dots sync`, then `dots sync --apply`. If a directory already exists,
compare it and back it up before replacing it. Run `dots skills --verify`
with both CLIs installed to check discovery without sending a prompt.

## Day to day

```bash
mise dot status                           # what is linked, missing or different
mise dot apply                            # link everything
mise bootstrap packages use -g brew:jq    # add and install a package
mise bootstrap packages apply             # install any missing packages
```

To manage a new app's config, move its folder to `~/.dotfiles/<app>`, add a line
to `dotfiles.toml` and run `mise dot apply`.

Karabiner replaces files when saving, so mise deploys its JSON as a regular
copy. After changing settings in the app, inspect both sides before syncing.

```bash
mise dot diff ~/.config/karabiner/karabiner.json
dots backup
dots backup --apply
git -C ~/.dotfiles diff -- karabiner/
```

Backup captures changed copy-mode files only. It does not commit, push or
archive the machine. Edits through symlinks already appear in Git.

Run `mise bootstrap packages prune --dry-run` before any prune: it removes
formulae that are not in `packages.toml`.
