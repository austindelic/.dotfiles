"""Read saved samples or build a temporary single-integration comparison."""

import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

from common import arg, home, repo

labels = [
    "first precmd",
    "first command",
    "key echo",
    "command",
    "first Tab",
    "cd",
    "typing median",
    "submit",
    "second Tab",
    "cd home",
    "cd repo",
    "cd subdir",
    "settled command",
]
budgets = {
    "first command": (100, 180),
    "first Tab": (50, 100),
    "second Tab": (20, 50),
    "cd": (15, 35),
}


def report():
    root = Path(os.getenv("XDG_STATE_HOME") or home / ".local/state") / "dots"
    found = False
    for file in sorted(root.glob("bench-v2-*.json")):
        history = json.loads(file.read_text())["history"]
        for row in history if arg("history") else history[-1:]:
            found = True
            print(
                file.stem,
                row["time"],
                row["git"][:8],
                row["plugins"][:8],
                "load",
                round(row["start_load"], 1),
            )
            for label, (med, p95) in budgets.items():
                times = sorted(r[labels.index(label)] for r in row["raw"]["current"])
                a = statistics.median(times)
                b = times[math.ceil(0.95 * len(times)) - 1]
                advice = {
                    "cd": "profile mise and Atuin hooks",
                    "first command": "review compinit and plugin startup",
                }
                print(
                    label,
                    len(times),
                    round(a, 1),
                    round(b, 1),
                    advice.get(label, "review completion widgets")
                    if a > med or b > p95
                    else "within proposed budget",
                )
    if not found:
        print("No saved samples. Use dots bench --apply.")


def variant(name):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = root / "zsh"
        shutil.copytree(
            repo / "zsh/config",
            cfg,
            symlinks=True,
            ignore=shutil.ignore_patterns("*.zwc*", ".zcomp*", ".zsh_history", ".zsh_sessions"),
        )
        rc = cfg / ".zshrc"
        if name == "mise":
            old = rc.read_text()
            lines = [l for l in old.splitlines() if "activate zsh" not in l]
            if len(lines) == len(old.splitlines()):
                sys.exit("Activation not found")
            rc.write_text("\n".join(lines) + "\n")
        else:
            if name not in ("fzf-tab", "fzf-git.sh", "zsh-vi-mode", "macos"):
                sys.exit("Choose mise, fzf-tab, fzf-git.sh, zsh-vi-mode or macos")
            bundle = (home / ".local/share/dots/active/init.zsh").read_text().splitlines()
            lines = [l for l in bundle if not (l.startswith("source ") and "/" + name + "/" in l)]
            if len(lines) != len(bundle) - 1:
                sys.exit("Expected one standalone source in active bundle")
            (cfg / "trial.zsh").write_text("\n".join(lines) + "\n")
            rc.write_text(
                rc.read_text().replace(
                    "_bundle=$_dots_bundle/init.zsh", "_bundle=$ZDOTDIR/trial.zsh"
                )
            )
        print("Current versus baseline without", name, flush=True)
        subprocess.run(
            [sys.executable, ".mise/lib/bench.py", arg("runs", "5"), cfg, "warm"],
            check=True,
            env={**os.environ, "usage_apply": "false", "usage_compare": "false"},
        )


if __name__ == "__main__":
    if arg("without"):
        variant(arg("without"))
    else:
        report()
