"""Collect function timings without printing terminal output or command arguments."""
import os
from pathlib import Path
import re
import tempfile

from bench import READY, measure


def profile(fd, expect):
    expect(READY)
    for line in (' :', ' builtin cd /tmp', ' builtin cd ~'):
        os.write(fd, line.encode() + b'\n')
        expect(READY)
    os.write(fd, b' print -rl -- $precmd_functions $preexec_functions $chpwd_functions > "$XDG_CACHE_HOME/hooks"; zprof > "$XDG_CACHE_HOME/times"\n')
    expect(READY)
    os.write(fd, b' exit\n')


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    measure(Path('zsh/config').resolve(), root, flags='-il', check=profile, profiling=True)
    hooks = set((root/'hooks').read_text().splitlines()) | {'precmd', 'preexec', 'chpwd'}
    scans = os.getenv("usage_scans") == "true"
    if scans:
        print("Observed scan and completion functions in a fresh shell")
    print('Self ms   Total ms   Calls   Function (* shell hook)')
    for line in (root/'times').read_text().split('\n\n')[0].splitlines():
        parts = line.split()
        if len(parts) == 9 and parts[0].endswith(')') and re.fullmatch(r'[\w.:+-]+', parts[-1]):
            name = parts[-1]
            if scans and not re.search(r"scan|audit|compinit|compdump|completion_inputs|_files|_path_files|_directories", name):
                continue
            if scans or float(parts[5]) >= 1 or name in hooks:
                print(f'{parts[5]:>7}   {parts[2]:>8}   {parts[1]:>5}   {"* " if name in hooks else "  "}{name}')
