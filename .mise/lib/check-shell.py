"""Local workstation checks. Keep all PTY output private, including failures."""

import os
import re
import subprocess
import tempfile
from pathlib import Path
from time import sleep

from bench import READY, measure

config = Path("zsh/config").resolve()
sessions = set()
completion_counts = set()


def check(fd, expect):
    def send(line):
        os.write(fd, (" " + line + "\n").encode())

    def verify(condition):
        send(condition + " && print PASS_$((6*7))")
        expect(b"PASS_42")
        expect(READY)

    verify(
        "(( $+commands[node] && $+commands[python3] && $+commands[clang] && $+functions[mise] )) && [[ -n $ATUIN_SESSION && ${_comps[dots]} == _dots ]]"
    )
    verify("[[ $_plugin_loader == sheldon ]] && (( $+functions[workspace] ))")
    verify("[[ $(bindkey -M viins '^G^B') == *fzf-git-branches-widget ]]")
    # Keep the fake command and history ID inside a subshell.
    (root / "history-end").unlink(missing_ok=True)
    verify(
        """( atuin() { print -r -- "$@" > "$TEST_ROOT/history-end"; }; """
        """ATUIN_HISTORY_ID=fixture; __atuin_preexec_time=$EPOCHREALTIME; """
        """(exit 17); _atuin_precmd; [[ -z $ATUIN_HISTORY_ID ]] )"""
    )
    for _ in range(100):
        if (root / "history-end").exists() and (root / "history-end").stat().st_size:
            break
        sleep(0.02)
    assert re.fullmatch(r"history end --hook --exit 17 --duration=\d+ -- fixture", (root / "history-end").read_text().strip())

    verify("[[ ${_comps[git]} == _git && -n ${_comps[cd]} ]]")
    send('print ${#_comps} > "$TEST_ROOT/count"')
    expect(READY)
    completion_counts.add(int((root / "count").read_text()))
    assert len(completion_counts) == 1, "Cold and warm completion tables differ"
    send('print -rn -- "$ATUIN_SESSION" > "$TEST_ROOT/session"')
    expect(READY)
    session = (root / "session").read_text()
    assert re.fullmatch("[a-f0-9]{12}7[a-f0-9]{3}[89ab][a-f0-9]{15}", session)
    assert session not in sessions
    sessions.add(session)
    keys = {
        "^I": "fzf-tab-complete",
        "^R": "atuin-search-viins",
        "^T": "fzf-file-widget",
        "^Gb": "fzf-git-branches-widget",
        "^[c": "fzf-cd-widget",
        "^[.": "insert-last-word",
        "^[[1;3C": "forward-word",
        "^[f": "shell-search",
        "^[[1;2D": "my-cd-back",
        "^X^P": "shell-palette",
        "^[p": "shell-projects",
    }
    for key, widget in keys.items():
        verify(f"[[ $(bindkey -M viins '{key}') == *{widget} ]]")
    verify("[[ $(bindkey -M vicmd '^X^P') == *shell-palette ]]")
    verify("[[ $POWERLEVEL9K_COMMAND_EXECUTION_TIME_THRESHOLD == 2 ]]")
    verify(
        """( atuin() { [[ $ATUIN_QUERY == dots && "$*" == *'--filter-mode directory'* ]] """
        """&& print dots_local; }; _zsh_autosuggest_fetch_suggestion dots; [[ $suggestion == dots_local ]] )"""
    )
    # A near match is only a hint. Running the corrected command would create a file.
    send('dotsfixture() { touch "$TEST_ROOT/executed"; }; dotsfixtuer; print result_$?')
    expect(b"Did you mean dotsfixture?")
    expect(b"result_127")
    expect(READY)
    assert not (root / "executed").exists()
    # Test the live editor after redraw, with a local scratch history stack.
    send(
        'fc -p; print -s -- "print dots_fixture_completion more"; '
        '_inspect() { local grey="$#BUFFER $(($#BUFFER + $#POSTDISPLAY)) fg=8"; '
        'print -r -- "${#region_highlight} ${#POSTDISPLAY} ${region_highlight[(Ie)$grey]}" > "$TEST_ROOT/editor"; '
        'BUFFER=""; zle accept-line }; zle -N _inspect; bindkey "^XQ" _inspect'
    )
    expect(READY)
    os.write(fd, b"print dots_fixture")
    expect(b"completion")
    # Typing through a suggestion reuses its suffix without an async refresh.
    os.write(fd, b"_")
    sleep(0.1)
    os.write(fd, b"\x18Q")
    expect(READY)
    colors, suggestion, grey = map(int, (root / "editor").read_text().split())
    assert colors >= 2 and suggestion and grey, "Expected syntax colors and a grey suggestion"
    # Ctrl-P recalls the scratch history entry with syntax highlighting.
    os.write(fd, b"\x10")
    expect(b"completion more")
    sleep(0.1)
    os.write(fd, b"\x18Q")
    expect(READY)
    colors, suggestion, _ = map(int, (root / "editor").read_text().split())
    assert colors and not suggestion, "Expected highlighted history without a grey suffix"
    # Accept one word and then the whole line without submitting either.
    send(
        """_inspect() { print -r -- "$BUFFER|$POSTDISPLAY" > "$TEST_ROOT/accepted"; """
        """BUFFER=""; zle accept-line }"""
    )
    expect(READY)
    for sequence, expected in (
        (b"\x1b[1;3C", "print dots_fixture_completion |more"),
        (b"\x1b[C", "print dots_fixture_completion more|"),
    ):
        os.write(fd, b"print dots_fixture")
        expect(b"completion more")
        os.write(fd, sequence + b"\x18Q")
        expect(READY)
        assert (root / "accepted").read_text().rstrip() == expected
    # Check the first redraw of a bracketed paste in both vi keymaps.
    send(
        """_inspect() { print -rn -- "$BUFFER" > "$TEST_ROOT/pasted"; """
        """print -r -- "$KEYMAP ${#region_highlight}" > "$TEST_ROOT/paste"; """
        """BUFFER=""; zle accept-line }; bindkey -M vicmd '^XQ' _inspect"""
    )
    expect(READY)
    for keymap in ("main", "vicmd"):
        if keymap == "vicmd":
            os.write(fd, b"\x1b")
            expect(b"\x1b[2 q")  # Normal-mode block cursor
        pasted = b'print "dots paste"\nprint second'
        os.write(fd, b"\x1b[200~" + pasted + b"\x1b[201~")
        expect(b"dots paste")
        sleep(0.1)  # ZLE skips highlighting when input is already queued.
        os.write(fd, b"\x18Q")
        expect(READY)
        assert (root / "pasted").read_bytes() == pasted
        mode, colors = (root / "paste").read_text().split()
        assert mode == keymap and int(colors) >= 2, "Missing pasted syntax colors"
    os.write(fd, b"i")  # The vi plugin retains command mode across prompts.
    # Inspect the completed command without executing the selected task.
    send('_inspect() { print -r -- "$BUFFER" > "$TEST_ROOT/buffer"; BUFFER=""; zle accept-line }')
    expect(READY)
    os.write(fd, b" : ~/.dotfiles/zsh/conf\t\x18Q")
    expect(READY)
    assert (root / "buffer").read_text().strip().rstrip("/") == ": ~/.dotfiles/zsh/config"
    os.write(fd, b" dots shell-test --por\t\x18Q")
    expect(READY)
    assert (root / "buffer").read_text().strip() == "dots shell-test --portable"
    verify(
        'source "$ZDOTDIR/.zshrc.d/fzf.zsh" && [[ $widgets[_dots_fuzzy_tab] != user:_dots_tab ]]'
    )
    # Intercept the fallback widget so ambiguous inputs never start a picker.
    send(
        'zle -A _dots_fuzzy_tab _saved_tab; _fallback() { LBUFFER="delegated"; RBUFFER="" }; zle -N _dots_fuzzy_tab _fallback; builtin cd "$TEST_ROOT/paths"'
    )
    expect(READY)
    for typed in (
        " git ./uni",
        " cd ./two",
        " cd ./sp",
        " cd ./caf",
        ' cd "./uni',
        " cd ./unique/",
        " cd ./uniX\x1b[D",
    ):
        os.write(fd, typed.encode() + b"\t\x18Q")
        expect(READY)
        assert (root / "buffer").read_text().strip() == "delegated", typed
    for typed, wanted in [(" cd ./lin", "cd ./link/"), (" cd ./.hi", "cd ./.hidden/")]:
        os.write(fd, typed.encode() + b"\t\x18Q")
        expect(READY)
        assert (root / "buffer").read_text().strip() == wanted
    send("zle -A _saved_tab _dots_fuzzy_tab; builtin cd ~")
    expect(READY)
    send(
        'for pathpart in two-a two-b unique link; do builtin cd "$TEST_ROOT/paths/$pathpart"; done; zoxide query --list > "$TEST_ROOT/immediate"; builtin cd ~'
    )
    expect(READY)
    send("fc -P")
    expect(READY)
    send("export FZF_DEFAULT_OPTS=--filter=nonexistent_action_42")
    expect(READY)
    send("print check_2\x1b[D\x18\x104")
    expect(b"check_42")
    expect(READY)
    send("print expanded_$(printf %s gs\x18 )")
    expect(b"expanded_gitstatus--short--branch")
    expect(READY)
    send("export FZF_DEFAULT_OPTS=--filter=sample")
    expect(READY)
    send("print kept\x1bp_buffer")
    expect(b"kept_buffer")
    expect(READY)
    verify('[[ $DOTS_PROBE == yes && $PWD == "$PROJECTS_HOME/sample dir" ]]')
    verify('builtin cd ~ && builtin cd "$PROJECTS_HOME/sample dir" && [[ $DOTS_PROBE == yes ]]')
    send("cd ~")
    expect(READY)
    verify("[[ -z $DOTS_PROBE ]]")
    send(
        r'unset FZF_DEFAULT_OPTS; zed() { [[ $1 == "$PROJECTS_HOME/sample dir/./a :\$b:2" ]] && print MATCH_$((6*7)) }; cd "$PROJECTS_HOME/sample dir"'
    )
    expect(READY)
    send("dev search needle")
    expect(b"first line")
    sleep(0.8)
    os.write(fd, b"\r")
    expect(b"MATCH_42")
    expect(READY)
    verify("[[ -s $ZSH_COMPDUMP ]]")
    send('if [[ ${DOTS_TASK_PROMPT:-auto} == auto ]]; then _dots_start_task_prompt "task list"; fi')
    expect(READY)
    verify(
        "[[ ${DOTS_TASK_PROMPT:-auto} != auto || ${POWERLEVEL9K_RIGHT_PROMPT_ELEMENTS[(I)taskwarrior]} -gt 0 ]]"
    )
    sleep(0.4)
    send("exit")


for flags in ("-c", "-lc"):
    subprocess.run(
        ["/bin/zsh", flags, "[[ -n $ZDOTDIR && ! -o interactive && ! -o zle ]]"], check=True
    )
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp).resolve()
    # Simulate a terminal launched outside another Homebrew shell. Verify that
    # a cache hit picks up the new caller's environment, even with spaces.
    for suffix in ("first path", "second path"):
        env = dict(os.environ, XDG_CACHE_HOME=temp, INFOPATH=suffix)
        for name in ("HOMEBREW_PREFIX", "HOMEBREW_CELLAR", "HOMEBREW_REPOSITORY"):
            env.pop(name, None)
        subprocess.run(
            [
                "/bin/zsh",
                "-lc",
                '[[ $HOMEBREW_PREFIX == /opt/homebrew && $INFOPATH == /opt/homebrew/share/info:"$1" ]]',
                "zsh",
                suffix,
            ],
            env=env,
            check=True,
        )
    assert (root / "zsh/brew.zsh").stat().st_size
    for name in ("two-a", "two-b", "space name", "café", "unique", ".hidden"):
        (root / "paths" / name).mkdir(parents=True)
    (root / "paths/link").symlink_to("unique")
    project = root / "Projects/sample dir"
    project.mkdir(parents=True)
    (project / ".mise.toml").write_text('[env]\nDOTS_PROBE = "yes"\n')
    (project / "a :$b").write_text("first line\nneedle\n")
    os.environ.update(
        PROJECTS_HOME=str(project.parent),
        TEST_ROOT=str(root),
        MISE_TRUSTED_CONFIG_PATHS=str(root),
        MISE_AUTO_INSTALL="0",
    )
    for flags in ("-il", "-i"):
        if flags == "-i":
            os.environ["_ZO_RESOLVE_SYMLINKS"] = "1"
        else:
            os.environ.pop("_ZO_RESOLVE_SYMLINKS", None)
        os.environ["_ZO_DATA_DIR"] = str(root / f"zoxide{flags}")
        measure(config, root / "cache", flags=flags, check=check)
        recorded = subprocess.check_output(["zoxide", "query", "--list"], text=True)
        for name in ("two-a", "two-b", "unique"):
            assert recorded.splitlines().count(str(root / "paths" / name)) == 1
        assert (str(root / "paths/link") in recorded.splitlines()) == (flags == "-il")
        assert str(project) in recorded.splitlines(), "Project missing from zoxide history"
        print(flags, "passed")
