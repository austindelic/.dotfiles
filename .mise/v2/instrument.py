"""Time each source in the active bundle without recording shell arguments."""

import os
import shutil
import statistics
import sys
import tempfile
from pathlib import Path

from common import arg, home, repo

sys.path.insert(0, str(repo / ".mise/lib"))
from bench import READY, measure


def finish(fd, expect):
    expect(READY)
    os.write(fd, b" print __plugin_$((6*7))\n")
    expect(b"__plugin_42")
    os.write(fd, b" exit\n")


def main():
    runs = int(arg("runs", "5"))
    if not 1 <= runs <= 100:
        sys.exit("Expected 1–100 samples")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        cfg = base / "config"
        shutil.copytree(
            repo / "zsh/config",
            cfg,
            symlinks=True,
            ignore=shutil.ignore_patterns("*.zwc*", ".zcomp*", ".zsh_history", ".zsh_sessions"),
        )
        rc = cfg / ".zshrc"
        old = rc.read_text()
        marker = "_bundle=$_dots_bundle/init.zsh"
        if old.count(marker) != 1:
            sys.exit("Unknown bundle initialization")
        rc.write_text(old.replace(marker, "_bundle=$ZDOTDIR/timed.zsh"))
        lines = ["zmodload zsh/datetime"]
        labels = []
        for line in (home / ".local/share/dots/active/init.zsh").read_text().splitlines():
            if not line.lstrip().startswith("source "):
                lines.append(line)
                continue
            labels.append(Path(line.strip().split("source ", 1)[1].strip('"')).name)
            lines.extend(
                [
                    "_dots_start=$EPOCHREALTIME",
                    line,
                    f'print -r -- "{len(labels) - 1} $((1000*(EPOCHREALTIME-_dots_start)))" >> "$ZDOTDIR/timings"',
                ]
            )
        (cfg / "timed.zsh").write_text("\n".join(lines) + "\n")
        cache = base / "cache"
        measure(cfg, cache, warmup=True)
        log = cfg / "timings"
        log.write_text("")
        for _ in range(runs):
            measure(cfg, cache, check=finish)
        samples = [[] for _ in labels]
        for line in log.read_text().splitlines():
            index, ms = line.split()
            samples[int(index)].append(float(ms))
        print("Median synchronous source time in ms (conditional sources may run fewer times)")
        if not any(samples):
            sys.exit("No bundle sources observed")
        for label, row in zip(labels, samples):
            if row:
                print(f"{statistics.median(row):8.2f} {len(row):3d} {label}")


if __name__ == "__main__":
    main()
