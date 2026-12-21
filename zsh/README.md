# Zsh on this Mac

Start a fresh shell with `exec zsh -l`. Run `palette` or press **Ctrl-X Ctrl-P**.
Type part of an action name, read the preview and press Enter. Escape cancels.
`palette help` lists actions in the current directory. The list includes
Git actions in a repository, plus Docker, Yazi, tldr, Claude and Codex when
installed. Selecting an AI action runs the CLI. `dots menu` opens the Gum
menu of checks and previews.

## Keys

Use left Option as Alt in Ghostty. The palette works in vi insert and
command modes. Other Option shortcuts below use insert mode.

| Keys | Action |
| --- | --- |
| Ctrl-X Ctrl-P | Palette |
| Option-P / Option-F | Jump to a project / search text and open a match in Zed |
| Option-G / Option-W | Repository root / worktree picker |
| Option-M / Option-O | Run a selected mise task / show TCP listeners |
| Option-Y / Option-C | Change directory through Yazi / fzf |
| Option-E or Ctrl-X Ctrl-E | Edit the current command in Zed |
| Option-S / Ctrl-X Space | Insert a snippet / expand the abbreviation before the cursor |
| Ctrl-G then b, f or h | Git branches, files or commits |
| Ctrl-R / Ctrl-T / Tab | Atuin history / insert a file / fzf completion |
| Option-Right / Right | Accept one word / the full grey suggestion at the end of the line |
| Option-. / Ctrl-Space | Last argument / accept suggestion if the OS passes the key |
| Shift-Left / Shift-Right / Shift-Up | Previous, next or parent directory |

Ghostty sends a distinct escape sequence for Option-Right so Option-F
still opens project search. After changing Ghostty settings, press
**Cmd-Shift-,** to reload them and run `exec zsh -l` in existing shells.

Grey suggestions look for a matching Atuin command in the current directory
first, then check in-memory history and finally global Atuin history.
Ctrl-R keeps its global search. If mise cannot resolve a mistyped command,
Zsh suggests close names and returns 127 without running the suggestion.

Bracketed multiline pastes stay in the editor for review until you press
Enter. The right prompt shows durations from two seconds and labels normal
and visual mode. Previous prompts collapse to a single character. Ghostty
requests a notification after 30 seconds if the window is unfocused.

For common file and directory commands, Tab completes a single plain directory starting with `~/`, `/`, `./` or
`../` at the end of the line directly. Quoted names, paths containing
spaces, ambiguous matches and options still go through fzf-tab.

macOS can intercept Ctrl-Space for input sources. Ctrl-P and Ctrl-F retain
vi editing behavior. The palette uses a chord to avoid those conflicts.
A directory jump preserves the pending command line and runs normal directory
hooks. Search keeps an encoded path separate from the result text, including when filenames contain tabs or colons.

## Projects

`workspace` picks a project, opens it in Zed and creates a split Zellij
session or a tab in the current session. `workspace .` uses the current directory. `workspace ~/Projects/app dev`
also starts the project’s declared `dev` mise task in the second pane.
Only supply a task for a trusted project. Use `workspace --preview .` to
check the layout and session name first. `workspace --resume .` can attach
to the worktree's named session from outside Zellij. The `watch` and `media`
layouts each accept two explicit task names, as in
`workspace --layout watch . dev test-watch`. Inside Zellij use the current
session. `p resume` selects a worktree first.

Set DOTS_PROJECT_TITLE=1 before startup for a directory-only terminal
title with an SSH marker. The default leaves titles to the terminal.

The Taskwarrior count loads after the first direct `task`, `td` or
`taskwarrior-tui` command. Set `DOTS_TASK_PROMPT=always` before starting
Zsh for a count from startup, or `off` to omit it.

- `p [query]` and `p work [query]` browse direct children of `~/Projects`
  and `~/work`. Set `PROJECTS_HOME` and `WORK_HOME` to override these roots.
  Use `p jump NAME` for a name that matches a subcommand. `wo`, `cproj`
  and `cdf` remain available.
- `p refresh` writes a private local Git index under `$XDG_CACHE_HOME/zsh/projects.json`.
  Refresh explicitly after edits or fetches. `p recent` prioritizes picker visits, then commit or directory time. `p dirty` and `p outdated` filter the index.
  Outdated means behind a local upstream reference. Use `p fetch --apply` in a trusted checkout for a network refresh.
  `p archive` lists clean repositories with commits older than 90 days for
  review only. It requires a recent fetch and index, a matching upstream,
  no other worktrees and no recent picker visit. Review other local
  branches separately. Set PROJECT_ROOTS to colon-separated extra roots.
  Use `p refresh --full` to bypass commit-date reuse.
- Previews show cached Git metadata, worktrees, language hints, README,
  mise tasks and a numeric PORT declared in mise. `p summary` checks the
  current repo. `p summary --cached` reuses its Git snapshot. Both check
  local version files, node_modules and a listener on the active PORT.
  These are hints. Set `ZSH_WARN_PRODUCTION=1` for an advisory based on
  NODE_ENV, APP_ENV or RAILS_ENV. It cannot verify the deployment target.
- `p new NAME`, `p clone URL [NAME]`, `p branch new NAME` and
  `p worktree new BRANCH [PATH]` create directories or Git objects immediately.
  The worktree defaults to a sibling of the repo. `p branch` switches local
  branches and `p worktree` jumps to an existing checkout.
- `p history [workspace|directory|session|global]` opens Atuin with a
  temporary filter. The default is workspace.

## Developer commands

| Command | Behavior |
| --- | --- |
| `dev` | List local package scripts, Make targets, runtime hints and mise tasks |
| `dev tasks [args...]` | Select and run a project task with the given arguments |
| `dev search [query]` | Live ripgrep search with bat preview and Zed line navigation |
| `abbr` / `snippets` | List abbreviations / copy a selection. Option-S inserts without executing |
| `ports [PORT]` / `freeport PORT` | Inspect listeners. Add `--apply` to freeport to select and confirm a PID |
| `fk [KILL]` | Pick a process, review its identity and retype its PID. Defaults to TERM |
| `logs FILE...` / `logs --docker NAME` | Follow files or container logs |
| `envdiff [DIR]` / `pathdoctor` | Compare mise environment names to DIR or home / inspect PATH |
| `scratch` / `serve [PORT]` | Enter a temporary directory / serve the current directory on 127.0.0.1, default 8000 |
| `retry N COMMAND [args...]` / `notify TEXT` | Try up to N times / show a macOS notification |
| `extract FILE` / `big [DIR]` / `recent [DIR]` | Extract a trusted archive / show 20 largest or newest entries |
| `copypath [FILE]` / `json [FILE...]` | Copy an absolute path / format JSON from files or stdin |

Add one `name|literal command` per line to `~/.config/zsh/snippets.local`.
For example, type `gs`, then Ctrl-X Space to inspect the expanded command.
Set `ZSH_NOTIFY_SECONDS=30` before starting Zsh to enable slow-command
notifications. They include elapsed time and exit status only. Use trusted
projects for mise commands. A project can define executable configuration.

## Plugins, caches and rollback

1. Run `dots plugins` to review pinned revisions in [plugins.toml](plugins.toml).
2. Run `dots plugins --apply` to provision Sheldon 0.8.6 through mise, fetch
   the pinned checkouts and publish the whole bundle through
   `~/.local/share/dots/active`. Start a new shell. Run `dots plugins --verify`
   to check revisions and `dots plugins --rollback` to preview switching back.
   Add `--apply` to switch to a previous bundle matching the current pins.
3. Check `print $_plugin_loader` for `sheldon`. A missing, stale or incomplete
   bundle leaves a basic shell with `dots` available. Run `dots plugins --apply`
   and `exec zsh -l` to recover. Repeat after editing pins.
   The vi registration optimization is specific to the pinned zsh-vi-mode.
   Review it when changing the revision.

The apply step also builds a completion snapshot with an isolated environment.
On a cold start, Zsh checks the shell version, loader, styles, ordered
function path, filenames and change times before using it. The normal
`compinit -i` permission and file-count checks still run. A mismatch triggers
ordinary registration and a background dump. Warm shells use their local
dump. After changing installed completions, repeat `dots plugins --apply`
to refresh the snapshot. File change times have one-second resolution.

The default highlighter uses native ZLE redraw, search and finish hooks
from a generated copy of the pinned plugin. This avoids wrapping every
completion widget. Use `ZSH_HIGHLIGHT_MODE=upstream zsh -l` for a comparison.
The upstream bindings also work when the generated file is unavailable.

Zoxide records logical directory visits in the background. A query immediately
after a jump may run before the write finishes. Physical path mode keeps
the original hook. Mise still updates the environment synchronously on cd.

Homebrew Atuin 18 gets a new session when the shell level changes, matching
[Atuin's initialization](https://raw.githubusercontent.com/atuinsh/atuin/main/crates/atuin/src/shell/atuin.zsh).
Zsh uses [sysread](https://zsh.sourceforge.io/Doc/Release/Zsh-Modules.html)
with the OS random source to generate a [UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html#section-5.7).
If that fails, Atuin handles generation. Session IDs stay out of the caches.

Atuin and zoxide initializers from Homebrew are cached by version and refreshed
after binary, config or activation script changes. When a shell needs Homebrew setup, it reuses
the Zsh code generated by `brew shellenv zsh` in a clean environment.
The code reads the caller's current PATH, MANPATH and INFOPATH. Changing
Homebrew or the generator invalidates this file. Session IDs and mise
activation remain dynamic. To rebuild just these caches and completion dumps,
run the following in Zsh. The next shell pays the cold startup cost.

```zsh
rm -f -- "$XDG_CACHE_HOME"/zsh/{brew,atuin-*,zoxide-*}.zsh(N) "$XDG_CACHE_HOME"/zsh/zcompdump-*(N.)
exec zsh -l
```

## Checking changes

`dots shell-test` needs the provisioned Mac, including Python 3.11+, fd,
fzf, rg, bat, jq, Node and Clang. It uses temporary projects and a mock
editor. CI runs the portable fixtures and syntax checks without timing gates.
Use `dots test` for deployment and `dots doctor` for machine state.

```zsh
dots bench --runs 20 --baseline /absolute/path/to/trusted/old-zdotdir
dots bench --cold --runs 6 --baseline /absolute/path/to/trusted/old-zdotdir
```

Omit the baseline to time only the current shell. This executes the supplied
startup files. Both sides use the live .zshenv, identical installed tools,
and a login PTY starting in the home directory. Run order alternates.
Warm runs prepopulate separate caches. Cold runs get fresh Zsh, completion
and Powerlevel10k caches with installed plugins, gitstatus and mise available.
First precmd measures the benchmark marker before ZLE accepts input. First command measures an
immediately queued expression through its expanded output. Key echo measures
one character. Command and cd include the redraw to the next ZLE input.
First Tab completes a unique directory prefix and waits for a ZLE widget.
The typing probe records the median echo time across ten separate edits
with 35 ms between each echo and the next key. Submit measures the final
Enter through the next input prompt. These timings are separate because
showing a key sooner can leave work for the next edit.

See [benchmark results and tradeoffs](../docs/zsh-benchmarks.md) for the measured changes.


## Local performance reference

Run `dots profile` for a cold-cache Zsh function profile. Self time excludes
nested calls. The profiler marks registered hooks with an asterisk and
discards the private terminal transcript. Use `dots bench --apply` to save
a warm reference, then `dots bench --compare` to show median changes in
milliseconds. A slowdown must exceed both 20% and 5 ms to be flagged.
Add `--cold` to both commands for a separate cold reference. Compare runs
at similar system load. The last ten runs are kept for each mode.
Use `--ready` to fill the editor buffer before timing Tab and Enter.
Queued and ready runs have independent histories. Both verify the edited
line and destination. The PTY cannot measure display latency.

Run `dots bench --navigation` for a separate one-pass test of an empty
folder, repository, subfolder, worktree, second project and environment
exit. It checks both the actual path and a fixture-specific mise variable.
Use `p reviews` for a network lookup of pull requests in the current
repository. The star marks the branch in the cached project index.
