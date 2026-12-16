"""Time actual PTY events, without printing the terminal transcript."""
import fcntl
import json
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
from time import monotonic, sleep

READY = b'\033[?2004h'  # ZLE enables bracketed paste when accepting input
PROMPT = '\uf179'.encode()  # first visible glyph of this Mac's P10k prompt


def measure(config, probe, warmup=False, *, flags="-il", check=None, profiling=False):
    home = Path.home()
    # Separate prompt and completion caches. Reuse installed binaries and mise metadata.
    probe.mkdir(exist_ok=True)
    cache = Path(os.environ.get('XDG_CACHE_HOME', home/'.cache'))
    for name in ('mise', 'gitstatus'):
        if (cache/name).exists() and not (probe/name).exists():
            (probe/name).symlink_to(cache/name)
    (probe / '.zshenv').write_text(('zmodload zsh/zprof\n' if profiling else '') + 'source ~/.zshenv\nexport ZDOTDIR=$BENCH_CONFIG\n')
    started = monotonic()
    pid, fd = pty.fork()
    if not pid:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 124, 0, 0))
        os.chdir(home)
        os.environ.update(XDG_CACHE_HOME=str(probe), ZDOTDIR=str(probe), BENCH_CONFIG=str(config), TERM='xterm-256color')
        os.execv('/bin/zsh', ['zsh', flags])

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
        if check:
            return check(fd, expect)
        if warmup:
            expect(READY)
            # Wait outside the timed region. A new shell can accept commands
            # before compdump has atomically published its first snapshot.
            os.write(fd, b' if [[ -n $_comp_dumpfile ]]; then until [[ -s $_comp_dumpfile ]]; do sleep .05; done; fi; print warm_$((6*7))\n')
            expect(b'warm_42')
            expect(READY)
            sleep(.4)  # allow P10k's idle cache writer to finish
            os.write(fd, b' exit\n')
            return
        # Queue input before the prompt. The expanded marker cannot match echo.
        os.write(fd, b' print __bench_$((40+2))\n')
        prompt = expect(PROMPT) - started
        first = expect(b'__bench_42') - started
        expect(READY)
        typing = timed(b'Q', b'Q')
        # Erase the probe character and execute a history-ignored no-op.
        command = timed(b'\x7f :\n')
        # A queued widget acknowledges Tab after ZLE returns from completion.
        timed(b" _bench_done() { print -nu2 __tab_done; BUFFER='' }; zle -N _bench_done; bindkey '^XZ' _bench_done\n")
        os.write(fd, b' : ~/.dotfiles/zsh/conf')
        sleep(.06)
        tab = timed(b'\t\x18Z', b'__tab_done')
        os.write(fd, b'\n')
        expect(READY)
        change = timed(b' builtin cd /tmp\n')
        # Use distinct letters to avoid matching a previous edit. Record
        # response across a line, including work left over from earlier edits.
        os.write(fd, b' : ')
        sleep(.08)
        keys = []
        for key in b'QWXYZUVTKL':
            char = bytes([key])
            keys.append(timed(char, char))
            sleep(.035)
        submit = timed(b'\n')
        os.write(fd, b' exit\n')
        return [v * 1000 for v in (prompt, first, typing, command, tab, change,
                                    statistics.median(keys), submit)]
    finally:
        os.close(fd)
        os.waitpid(pid, 0)


def main():
    count, baseline, mode = sys.argv[1:]
    if not count.isdecimal() or not 1 <= int(count) <= 100:
        raise SystemExit('Use --runs 1 through 100')
    compare = os.getenv("usage_compare") == "true"
    save = os.getenv("usage_apply") == "true"
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state")
    reference = state / "dots" / f"bench-{mode}.json"
    previous = {}
    if compare:
        if not reference.is_file():
            raise SystemExit("No saved reference for this mode. Run dots bench --apply with the same cache mode first.")
        previous = json.loads(reference.read_text())
        print(f"Saved reference: {previous['count']} runs, load {previous['load']:.1f}")
    configs = {'current': Path('zsh/config').resolve()}
    if baseline:
        configs['baseline'] = Path(os.environ.get('MISE_ORIGINAL_CWD', '.')) / baseline
        if not (configs['baseline'] / '.zshrc').is_file():
            raise SystemExit('Expected an absolute baseline directory containing .zshrc')
    results = {k: [] for k in configs}
    load = os.getloadavg()[0]
    with tempfile.TemporaryDirectory() as tmp:
        if mode == 'warm':
            for key, config in configs.items():
                measure(config.resolve(), Path(tmp)/key, warmup=True)
        for i in range(int(count)):
            for key in list(configs)[::1 if i % 2 == 0 else -1]:
                probe = Path(tmp)/(key if mode == 'warm' else f'{key}-{i}')
                results[key].append(measure(configs[key].resolve(), probe))
    print(f"One-minute load average {load:.1f} to {os.getloadavg()[0]:.1f} on {os.cpu_count()} logical CPUs")
    print(f'{count} {mode} runs per config, milliseconds (median / p95)')
    print('metric'.ljust(16), *(k.rjust(17) for k in configs))
    medians = {}
    for index, label in enumerate(('prompt paint', 'first command', 'key echo', 'command', 'first Tab', 'cd', 'typing median', 'submit')):
        row = []
        for samples in results.values():
            values = sorted(sample[index] for sample in samples)
            p95 = values[math.ceil(.95 * len(values)) - 1]
            row.append(f'{statistics.median(values):8.1f} / {p95:6.1f}')
        current = statistics.median(sample[index] for sample in results['current'])
        medians[label] = current
        if previous:
            old = previous['medians'][label]
            change = current - old
            flag = ' slower' if change > max(5, old * .2) else ''
            row.append(f'{change:+8.1f} ms{flag}')
        print(label.ljust(16), *row)
    if save:
        reference.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile('w', dir=reference.parent, delete=False) as f:
            json.dump(dict(medians=medians, count=int(count), load=load), f)
        os.replace(f.name, reference)
        print(f'Saved {reference}')


if __name__ == '__main__':
    main()
