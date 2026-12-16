# Workstation guide

## Choose a profile

The normal setup in the [README](../README.md) uses all four default groups.
The core profile uses Python, Node and uv plus a small CLI package and
dotfile selection. It needs no private runtime. With the checkout in
your home directory, Homebrew, Git LFS and mise installed, run the
following from the checkout on a new account.

```sh
mise trust .mise.toml
mise run profiles --minimal
mise run profiles --minimal --apply
cd ~
mise bootstrap --dry-run
mise bootstrap
cd ~/.dotfiles
mise install --locked
mise run personal --apply
mise run plugins --apply
```

The generator refuses an existing mise directory. The minimal configuration
is a copy. Review updates against the source before replacing it. Hardware
is opt-in. Use the installed jq on macOS. Check Xcode selection and Homebrew
with `mise run readiness --private`. This includes a network check against
the actual private repository. `dots profiles --test` resolves both tool
lists offline. Update the corresponding fixture whenever changing the lists.

## Private files and recovery

- Zed reads a private regular file. `dots personal --capture` previews
  recording differences from shared defaults. Add `--apply` to capture.
  After changing defaults, use `dots personal --render` and review before
  applying. Rendering backs up the current file and normalizes JSON formatting.
  The overlay works at top-level key granularity. Recapture after GUI changes.
- The same task seeds missing Atuin and Zellij files. Existing files stay
  local. Use `dots inventory` to locate private settings and see how many
  dotenv keys reach tasks. Keep service secrets in Keychain. Shared global
  dotenv values can reach subprocesses, including editors started there.
- Back up the private Zed overlay, app settings, SSH material, user Git
  includes, ignored mise manifests, Zen profile and private skills separately
  in encrypted storage. Restore to a temporary directory first. Compare
  ownership, permissions and contents locally. Reauthorize applications
  through their login flows. Never paste a raw report into a public issue.
- For an unusable shell, start `/bin/zsh -f`. Set
  `export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin`,
  change to `~/.dotfiles` and run `mise run plugins --verify`.
  Preview `mise run plugins --rollback` or rebuild with
  `mise run plugins --apply`. Start `exec /bin/zsh -l`.
- `dots snapshot --recover NAME` verifies checksums and lists differences.
  With `--apply` it creates a private recovery directory. Compare the
  files before copying any back. Checksums detect corruption and do not
  authenticate an archive. Only use your own archives. The list flags
  storage above 2 GiB or more than ten archives. No automatic deletion.
- Use `dots backup` or `dots restore` to resolve a divergent Karabiner
  copy before `dots sync --apply`. Use `dots finder` and `dots finder --undo`
  to review preferences. Apply explicitly to record or restore prior values.

## Health and maintenance

| Command | Result |
| --- | --- |
| `dots doctor --json` | Named checks, outcomes, suggested actions and elapsed milliseconds |
| `dots doctor --strict` | Also fail on optional warnings, including a missing successful weekly report |
| `dots report --support` | Allowlisted check results only, with no raw command logs |
| `dots report --diff` | Local differences between the last two saved reports |
| `dots doctor --compare` | Check status changes since the last report |
| `dots packages --projects` | Local runtime declarations to review before pruning |
| `dots drill --locked` | Disposable Git rerere and mise history checks plus public downloads |
| `dots privacy` | Disposable canary, history and private overlay checks |
| `dots keys` | Active and disabled Karabiner rules, bindings and Ghostty validation |
| `dots keys --probe` | One foreground test chord. Never enter secrets here |
| `dots find --open QUERY` | Pick a tracked line and open it in Zed |
| `dots why TOOL` | Shell precedence from the caller, binaries and mise selection |

Use mise for Python, Node, Rust, Cargo, LLVM and the default FFmpeg.
A second Homebrew FFmpeg can differ in available filters. Test both with
`dots media providers`. Check `CC`, `CXX` and SDK agreement with
`dots lab native`. It uses ccache only in the temporary CMake build.
Review the private creative runtime's zero delay and the prerelease AI CLI
exception when updating. The lock at introduction of these checks used
0.13.0 and 0.3.0-rc.2 respectively. Restore the matching config, locks
and sidecars together before reinstalling. No machine-wide pruning is automatic.

The weekly LaunchAgent writes private reports. A successful run must be
less than nine days old. `dots weekly` previews the plist. A manual
`dots report --apply` does not refresh the scheduled timestamp.

## Editors and projects

Zed provides the workspace GUI. Cmd-K then Shift-T opens tasks, Shift-R
selects the mise test task and Shift-D opens diagnostics. The check, test
and lint templates run at the worktree root. Use only tasks the project
declares. In Neovim use leader then m t to choose a mise task for Overseer.
`dots editors` compares the writable Neovim lock with its Git seed and
checks Yazi. Apply to seed missing files. Review plugin updates before
copying the new lock back into Git. `dots editors --smoke` needs an
installed cache. Yazi g Z opens selections in Zed, g Y copies relative
paths, and g M previews contact sheets. Zellij is the local workspace
launcher. tmux remains available for existing remote workflows.

`dev search` takes `--changed`, `--src` or `--tests`. Use
`dev wait 3000 30 /health` for a bounded loopback HTTP check or omit
the path for TCP. `dev api 3000 status` keeps only selected JSON fields.
`dev compose PROFILE` lists services before starting with `--apply`.
`retry 3 --timeout 10 COMMAND` runs an external command with a per-attempt
limit and capped backoff. Only retry safe operations. `scratch NAME` creates a
private directory. `scratch list` flags old ones. `scratch keep` removes
the marker in the current scratch directory. Nothing sweeps these directories.

## Local workflows

- `dots media inspect FILE` prints selected stream metadata. Check
  `--preset landscape` or `vertical` for H.264 1080p orientation and
  yuv420p, or `archive` for ProRes, with `dots media check FILE`.
  These are starting presets. `dots media fonts FILE` reads one
  Family:Style per line. `dots media csv FILE` shows aggregates only.
  `dots media sheet FILE` and `dots media ocr FILE` create products only
  with `--apply`. Receipts include hashes under the private products
  directory. Use trusted local inputs. OCR output contains document text.
- `dots lab rust` builds disposable crates with installed Rust versions.
  `android` checks the SDK. `ios` lists available devices. A selected
  simulator boots only with its ID and `--apply`. `simulator` tests a
  temporary device set and an unsigned build. `hdl` needs the optional
  tool suite. `filter` checks a passive RC circuit, `drc` tests a
  deliberately invalid board and `board FILE --apply` writes a separate
  KiCad report. `cache` is a negative experiment. Keep global caching
  disabled if the changed dotenv fails to propagate.
- `dots context trust` displays mise trust. `dots context tools` reads
  optional required and optional arrays in a project .capabilities.toml.
  `dots context model --model TAG` only queries the loopback Ollama endpoint.
  `dots context handoff` accepts `--goal`, `--checks`, `--risk` and
  `--next`. Add `--apply` for a local note. No automatic sharing.
  `dots context worktree --apply` creates a detached checkout from HEAD.
  Use its printed cache and build paths explicitly. Before removal inspect
  `git status` and `git log --oneline HEAD --not --branches --remotes`.
  Preserve commits and edits first. Avoid forced removal.
