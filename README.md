# Dotfiles · macOS workstation

**mise / Zsh / Sheldon / Ghostty / Zellij**

[Public starter](docs/v2.md) · [Profile comparison](docs/v2.md#start-small) · [Terminal demo](docs/demo.cast) · [Benchmarks](docs/zsh-benchmarks.md)

Start with the public starter on a fresh machine. The full installation below includes private dependencies.

[mise](https://mise.jdx.dev) links the config files, installs the Homebrew
packages and installs the dev tools.

| File                        | What it holds                             |
| --------------------------- | ----------------------------------------- |
| `mise/conf.d/dotfiles.toml` | Which files are linked where              |
| `mise/conf.d/packages.toml` | Homebrew formulae, apps and fonts (macOS) |
| `mise/config.toml`          | Core tools, profile includes and settings       |

Read the [workstation guide](docs/workstation.md) for a public minimal install,
private settings, recovery, editor shortcuts, media and SDK checks.

## New Mac

Install Homebrew, then mise, Git LFS and the GitHub CLI. Sign in to GitHub, because one of
the dev tools comes from a private repo:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
/opt/homebrew/bin/brew install mise gh git-lfs
/opt/homebrew/bin/git-lfs install
/opt/homebrew/bin/gh auth login
```

Clone the repo and create an empty local environment file. Leave credentials in Keychain when possible.

```bash
git clone https://github.com/austindelic/.dotfiles.git ~/.dotfiles
git -C ~/.dotfiles lfs pull
touch ~/.dotfiles/mise/.env
chmod 600 ~/.dotfiles/mise/.env
```

Preview and run the setup. Zen is optional and uses a [local profile](#zen-browser).

```bash
export PATH="/opt/homebrew/bin:$PATH"
export MISE_CONFIG_DIR=~/.dotfiles/mise
mise bootstrap --dry-run
mise bootstrap
unset MISE_CONFIG_DIR
cd ~/.dotfiles
mise trust .mise.toml
mise install --locked prek gitleaks gum fnox
mise exec -- prek install
mise run personal --apply
mise run editors --apply
mise run plugins --apply
exec zsh -l
```

`MISE_CONFIG_DIR` is only needed the first time, before the links exist.

## Repository layout

- Each app directory contains its settings. The deployment manifest maps
  them into the home directory. Keep machine-specific rules in ignored
  `mise/conf.d/*.local.toml` files and back them up separately.
- [Tasks](.mise/tasks/) are executable entry points. [Helpers](.mise/lib/)
  contain the scripts and test fixtures they use.
- The [Zsh guide](zsh/README.md) covers everyday use and rollback.
  [Benchmark history](docs/zsh-benchmarks.md) records the experiments.

## Zen browser

Open `about:profiles` in Zen and find the root directory for the active
profile. Create `mise/conf.d/zen.local.toml` with the actual folder name
in place of `PROFILE`. Skip this step on machines without Zen.

```toml
[dotfiles]
"~/Library/Application Support/zen/Profiles/PROFILE" = { source = "~/.dotfiles/zen", mode = "symlink-each", exclude = [".DS_Store"] }
```

Run `dots sync` and review before `dots sync --apply`. On an existing Mac,
the first pass links the new local manifest. Repeat the preview and apply
to link the stylesheet if needed.

## Managing this Mac

Run `dots` in Zsh from any directory to list the tasks. In an existing shell,
load the function once with `source ~/.dotfiles/zsh/config/.zshrc.d/dots.zsh`.
Outside Zsh, use `mise -C ~/.dotfiles run doctor` or another task name.

| Command | What it does |
| --- | --- |
| `dots doctor` | Check bootstrap state, tool requests against locks, npm sidecars, Git LFS and Zsh syntax. |
| `dots readiness` | Check prerequisites, list machine-only paths and test a temporary deployment from HEAD. |
| `dots why node` | Show PATH order, the mise provider, source and version lock for the calling project. |
| `dots find [text]` | Search tracked settings and shortcuts. Omit text to open fzf. |
| `dots maintain` | Run the health report and open a menu of checks and previews. |
| `dots snapshot` | Preview an archive of tracked working files. Add `--apply` to save it. |
| `dots profile` | Show Zsh function timings for startup, a command and two directory changes. |
| `dots status` | Show Git changes and deployed file drift. |
| `dots sync` | Preview deploying repo files to this Mac. |
| `dots backup` | Preview copying app edits back to the repo. |
| `dots update` | Preview upgrades to mise tools and declared, installed packages. |
| `dots clean` | Preview pruning unused mise versions and Homebrew cleanup. |
| `dots audit` | Classify formula renames and runtime dependencies, distinguish shims and show stale skill records. |
| `dots skills` | Check both sets of links. Add `--verify` to query Codex and Claude directly. |
| `dots test` | Test file deployment and edit capture in a temporary home without installing tools. |
| `dots bench` | Measure Zsh prompt, first command, typing, Tab and directory changes in a PTY. |
| `dots plugins` | Preview pinned Sheldon plugins. Add `--apply` to generate the bundle. |
| `dots shell-test` | Test interactive shells and developer workflows. Use `--portable` for just the isolated CI fixtures. |
| `dots edit` | Open the repo in Zed. |
| `dots upgrade` | Alias for `dots update`, with identical preview and apply behaviour. |
| `dots restore` | Preview restoring Karabiner from this checkout. Applying saves the current file first. |
| `dots report` | Show health, Git status, package audit and disk usage. |
| `dots weekly` | Preview installing the Monday 9am report LaunchAgent. |
| `dots menu` | Choose a check or preview interactively with Gum. |

Use Tab for task and flag completion in Zsh.
Review the preview before adding `--apply` to a command that supports it. Cleanup can remove versions needed by projects mise hasn't seen.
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

## Local reports and recovery

`dots report --apply` replaces `~/.local/state/dots/latest.txt` atomically.
`dots weekly --apply` loads a user LaunchAgent that runs it every Monday at
09:00 local time. The report stays on this Mac and includes paths and skill
names. It never applies upgrades or cleanup. Check the agent with
`mise -E weekly bootstrap macos launchd-agents status`. To disable it, run
`launchctl disable gui/$(id -u)/dev.mise.dots-health` and
`launchctl bootout gui/$(id -u)/dev.mise.dots-health`.

`dots restore --apply` writes a recovery copy under `~/.local/state/dots/`
before replacing a changed Karabiner JSON. For symlinks, inspect the Git diff
and history of the source in this checkout. Restoring a symlink cannot recover
an older version of its contents.

### Recovery snapshots

`dots update --apply` saves a snapshot before upgrading. The archive lives
under `$XDG_STATE_HOME/dots/snapshots` (default `~/.local/state/dots/snapshots`).
It includes current tracked files, including edits. Deleted, ignored and
untracked files, installed packages and live app copies are outside its scope.
Keep it private. Extract into a new directory and compare before restoring
individual files. Archives are retained until you remove them.

```sh
dots snapshot --list
dots snapshot --recover "$archive_basename"
dots snapshot --recover "$archive_basename" --apply
```

## Tool profiles

The default workstation includes systems (Rust, Clang, Zig and Odin),
creative (FFmpeg, Typst and the private runtime), AI (Ollama and CLIs)
and mobile (Java and Mirroir). Each tool has one declaration. Hardware
remains opt-in. To make a group optional, remove its include from
`mise/config.toml`, refresh the global lock and enable it with `mise -E NAME`.
The systems profile also supplies the compiler and SDK variables. The
creative runtime requires GitHub access.

Run these from any directory after bootstrap.

```sh
mise -E hardware install --dry-run
mise -E finder bootstrap macos defaults apply --dry-run
```

Remove `--dry-run` to install a selected toolset or enable Finder's path bar,
status bar and filename extensions. Activate optional tools in a shell with
`mise -E hardware exec -- veryl --version` or use `MISE_ENV` for the session.
The shared Git config carries rebase preferences. Keep identity and signing
in the higher-priority local ~/.gitconfig.

## OpenRouter

`with-openrouter command [args...]` uses macOS security to read the login Keychain
item with service `openrouter` and account matching `id -un`. Create that item
in Keychain Access if necessary. Verify access without displaying the value
with `with-openrouter sh -c 'test -n "$OPENROUTER_API_KEY"'`.
Once verified, remove the corresponding assignment from the ignored
`mise/.env` and start a fresh login session. Existing assignments there
remain globally exported until removed. The wrapper never changes stored keys. Run only trusted commands. fnox redacts matching values from piped or redirected output. Terminal output remains interactive.

## Validation and lockfiles

`mise.lock` pins the four repository tools. `mise/mise.lock` records the
global development tools from the committed configuration. Both target
Apple Silicon. Review local tool changes before refreshing with
`mise lock --global --platform macos-arm64` from this checkout. Check for
new sidecars and private sources before staging. Use `--bump` deliberately.

Run `mise exec -- prek run --all-files` and `dots test` before sharing.
The Git hook checks staged content with Gitleaks and rejects private Zed settings.
CI scans the proposed commit range when it has a base and scans the checkout
otherwise. It runs isolated deployment and portable shell tests. Review
changed npm sidecars before refreshing the independent checksums with
`git ls-files mise/.mise/locks | xargs shasum -a 256 > .mise/sidecars.sha256`.

## Zsh

Open a new terminal and press **Ctrl-X Ctrl-P** for the action palette.
Run `palette help` for actions available here, `p help` for project commands
and `abbr` for snippets. See the [Zsh guide](zsh/README.md) for the full
keymap, Sheldon setup and rollback, opt-ins and tests.
