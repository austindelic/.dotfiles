"""Inspect shell setup on demand. Heuristics are candidates for profiling."""

import collections
import os
import re
from pathlib import Path

from common import repo

base = repo / "zsh/config"


def main():
    init = collections.defaultdict(list)
    paths = collections.Counter(
        Path(p).resolve() for p in os.getenv("DOTS_CALLER_PATH", os.environ["PATH"]).split(":") if p
    )
    print("Duplicate PATH entries", sum(n - 1 for n in paths.values()))
    for f in [base / ".zshrc", repo / "zsh/.zshenv", *sorted((base / ".zshrc.d").glob("*.zsh"))]:
        for i, line in enumerate(f.read_text().splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            location = f"{f.relative_to(repo)}:{i}"
            for m in re.finditer(
                r"(?:_load_shell_init +|\b)([\w-]+) (?:init|activate) zsh|^_load_shell_init ([\w-]+)",
                line,
            ):
                init[m[1] or m[2]].append(location)
            if re.search(r"\b(find|fd|compaudit)\s|\*\*/", line):
                print("Review scan", location)
    for tool, lines in init.items():
        print("Repeated initializer" if len(lines) > 1 else "Initializer", tool, *lines)
    print("Confirm candidates with dots profile and dots bench --without.")


if __name__ == "__main__":
    main()
