# Dotfiles

[mise](https://mise.jdx.dev) links the config files, installs the Homebrew
packages and installs the dev tools.

| File                        | What it holds                             |
| --------------------------- | ----------------------------------------- |
| `mise/conf.d/dotfiles.toml` | Which files are linked where              |
| `mise/conf.d/packages.toml` | Homebrew formulae, apps and fonts (macOS) |
| `mise/config.toml`          | Dev tools, environment and settings       |

## New Mac

Install Homebrew, then mise and the GitHub CLI. Sign in to GitHub, because one of
the dev tools comes from a private repo:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
/opt/homebrew/bin/brew install mise gh
/opt/homebrew/bin/gh auth login
```

Clone the repo and add your API keys to `mise/.env`, which is not in git:

```bash
git clone https://github.com/austindelic/.dotfiles.git ~/.dotfiles
cp ~/.dotfiles/mise/.env.example ~/.dotfiles/mise/.env
```

In `mise/conf.d/dotfiles.toml`, change the Zen profile folder to the one on this
Mac. Then preview and run the setup:

```bash
export PATH="/opt/homebrew/bin:$PATH"
export MISE_CONFIG_DIR=~/.dotfiles/mise
mise bootstrap --dry-run
mise bootstrap
```

`MISE_CONFIG_DIR` is only needed the first time, before the links exist.

## Day to day

```bash
mise dot status                           # what is linked, missing or different
mise dot apply                            # link everything
mise bootstrap packages use -g brew:jq    # add and install a package
mise bootstrap packages apply             # install any missing packages
```

To manage a new app's config, move its folder to `~/.dotfiles/<app>`, add a line
to `dotfiles.toml` and run `mise dot apply`.

Some apps, such as Karabiner, can replace a link with a normal file when they
save. `mise dot status` then shows "exists but is not a symlink". Copy the new
version back here before linking it again, because `--force` discards it:

```bash
cp ~/.config/karabiner/karabiner.json ~/.dotfiles/karabiner/
mise dot apply --force ~/.config/karabiner
```

Run `mise bootstrap packages prune --dry-run` before any prune: it removes
formulae that are not in `packages.toml`.
