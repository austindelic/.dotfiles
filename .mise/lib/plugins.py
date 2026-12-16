"""Validate one immutable bundle before publishing a single directory link."""

import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

root = Path.home() / ".local/share/dots"
active = root / "active"
previous = root / "previous"


def current():
    return (active if active.is_symlink() else root / "sheldon").resolve()


def verify(data):
    for entry in tomllib.loads(Path("zsh/plugins.toml").read_text())["plugins"].values():
        if "inline" in entry:
            continue
        repo = data / "repos/github.com" / entry["github"].lower()

        def git(*args, repo=repo):
            return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()

        if git("rev-parse", "HEAD") != entry["rev"] or git("status", "--porcelain"):
            sys.exit("Unexpected plugin revision or local changes in " + entry["github"])
    print("All Sheldon checkouts match manifest")


def point(name, dest):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        link = Path(tmp) / "pointer"
        link.symlink_to(dest)
        os.replace(link, name)


action = sys.argv[1]
data = (
    Path(sys.argv[2])
    if len(sys.argv) > 2
    else previous.resolve()
    if action == "rollback"
    else current()
)
verify(data)
if action in ("publish", "rollback"):
    for name in (
        "init.zsh",
        "highlight.zsh",
        "comp-"
        + subprocess.check_output(["/bin/zsh", "-fc", "print $ZSH_VERSION"], text=True).strip(),
    ):
        if not (data / name).stat().st_size:
            sys.exit("Empty bundle component")
    print("Select", data.name)
    if os.getenv("usage_apply") == "true":
        if current().is_dir():
            point(previous, current())
        point(active, data)
