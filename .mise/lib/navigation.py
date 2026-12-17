"""Compare verified directory transitions without loading any user project."""

import os
import subprocess
import tempfile
from pathlib import Path
from time import monotonic

from bench import READY, measure


def check(fd, expect):
    expect(READY)
    for label, target, wanted in [
        ("empty", "empty", ""),
        ("project", "source", "one"),
        ("subfolder", "source/sub", "one"),
        ("worktree", "branch", "one"),
        ("second project", "other", "two"),
        ("leave project", "empty", ""),
    ]:
        os.write(
            fd,
            f""" _visit() {{ BUFFER=' builtin cd "$NAV_ROOT/{target}"'; CURSOR=$#BUFFER; print -nu2 __filled }}; zle -N _visit; bindkey "^XA" _visit\n""".encode(),
        )
        expect(READY)
        os.write(fd, b"\x18A")
        expect(b"__filled")
        start = monotonic()
        os.write(fd, b"\n")
        expect(READY)
        elapsed = monotonic() - start
        os.write(
            fd,
            f''' [[ $PWD == "$NAV_ROOT/{target}" && $DOTS_NAV == "{wanted}" ]] && print valid_$((6*7))\n'''.encode(),
        )
        expect(b"valid_42")
        expect(READY)
        print(label, round(elapsed * 1000, 1), "ms")
    os.write(fd, b" exit\n")


with tempfile.TemporaryDirectory(prefix="navigation ") as directory:
    root = Path(directory).resolve()
    source = root / "source"
    for name in ("empty", "source/sub", "other"):
        (root / name).mkdir(parents=True)
    os.environ.update(
        MISE_TRUSTED_CONFIG_PATHS=str(root),
        MISE_AUTO_INSTALL="0",
        NAV_ROOT=str(root),
        _ZO_DATA_DIR=str(root / "zo"),
        GIT_CONFIG_GLOBAL="/dev/null",
        GIT_CONFIG_NOSYSTEM="1",
    )
    for name, value in [("source", "one"), ("other", "two")]:
        (root / name / ".mise.toml").write_text(f'[env]\nDOTS_NAV = "{value}"\n')

    def git(*args):
        subprocess.run(["git", "-C", source, *args], check=True, timeout=20)

    git("init", "-q", "-b", "main")
    git("add", ".mise.toml")
    if os.getenv("usage_large") == "true":
        for i in range(10000):
            (source / "sub" / str(i)).touch()
        git("add", "sub")
        assert len(subprocess.check_output(["git", "-C", source, "ls-files", "sub"]).splitlines()) == 10000
    git(
        "-c",
        "user.name=fixture",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "fixture",
    )
    git("worktree", "add", "-q", "--detach", str(root / "branch"))
    measure(Path("zsh/config").resolve(), root / "cache", check=check)
