"""Time actual PTY events, without printing the terminal transcript."""
import fcntl
import math
import os
from pathlib import Path
import pty
import select
import statistics
import struct
import sys
import tempfile
import termios
from time import monotonic

READY = b'\033[?2004h'  # ZLE enables bracketed paste when accepting input
PROMPT = b'\033[J'       # first clear-to-end sequence in the P10k prompt


def measure(config, probe):
    home = Path.home()
    # Only redirect ZDOTDIR in the child. Keep tool, plugin and auth locations.
    (probe / '.zshenv').write_text('source ~/.zshenv\nexport ZDOTDIR=$BENCH_CONFIG\n')
    started = monotonic()
    pid, fd = pty.fork()
    if not pid:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 124, 0, 0))
        os.chdir(home)
        os.environ.update(ZDOTDIR=str(probe), BENCH_CONFIG=str(config), TERM='xterm-256color')
        os.execv('/bin/zsh', ['zsh', '-il'])

    pending = bytearray()

    def expect(marker):
        deadline = monotonic() + 15
        while marker not in pending:
            delay = deadline - monotonic()
            if delay <= 0 or not select.select([fd], [], [], delay)[0]:
                raise TimeoutError(f'No PTY response for {marker!r} from {config}')
            chunk = os.read(fd, 65536)
            if not chunk:
                raise RuntimeError('Zsh closed before completing the probe')
            pending.extend(chunk)
        del pending[:pending.index(marker) + len(marker)]
        return monotonic()

    def timed(keys, marker=READY):
        before = monotonic()
        os.write(fd, keys)
        return expect(marker) - before

    try:
        # Queue input before the prompt. The expanded marker cannot match echo.
        os.write(fd, b' print __bench_$((40+2))\n')
        prompt = expect(PROMPT) - started
        first = expect(b'__bench_42') - started
        expect(READY)
        typing = timed(b'Q', b'Q')
        # Erase the probe character and execute a history-ignored no-op.
        command = timed(b'\x7f :\n')
        change = timed(b' builtin cd /tmp\n')
        os.write(fd, b' exit\n')
        return [v * 1000 for v in (prompt, first, typing, command, change)]
    finally:
        os.close(fd)
        os.waitpid(pid, 0)


def main():
    count, baseline = sys.argv[1:]
    if not count.isdecimal() or not 1 <= int(count) <= 100:
        raise SystemExit('Use --runs 1 through 100')
    configs = {'current': Path('zsh/config').resolve()}
    if baseline:
        configs['baseline'] = Path(os.environ.get('MISE_ORIGINAL_CWD', '.')) / baseline
        if not (configs['baseline'] / '.zshrc').is_file():
            raise SystemExit('Expected an absolute baseline directory containing .zshrc')
    results = {k: [] for k in configs}
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(int(count) + 1):
            for key in list(configs)[::1 if i % 2 == 0 else -1]:
                sample = measure(configs[key].resolve(), Path(tmp))
                if i:  # exclude the warm-up
                    results[key].append(sample)
    print(f'{count} warm runs per config, milliseconds (median / p95)')
    print('metric'.ljust(16), *(k.rjust(17) for k in configs))
    for index, label in enumerate(('prompt paint', 'first command', 'key echo', 'command', 'cd')):
        row = []
        for samples in results.values():
            values = sorted(sample[index] for sample in samples)
            p95 = values[math.ceil(.95 * len(values)) - 1]
            row.append(f'{statistics.median(values):8.1f} / {p95:6.1f}')
        print(label.ljust(16), *row)


if __name__ == '__main__':
    main()
